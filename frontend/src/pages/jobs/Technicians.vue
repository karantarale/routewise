<script setup>
// Every technician with skills, hours and how full the chosen day is.
import {
	Avatar,
	Badge,
	Breadcrumbs,
	Button,
	Dropdown,
	PageHeader,
	Progress,
	Tooltip,
} from "frappe-ui";
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from "frappe-ui/list";
import { useMediaQuery } from "@vueuse/core";
import { computed, onMounted, reactive, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { call } from "@/lib/api";
import { dayOf } from "@/lib/day";
import { addDays, fmtDay, fmtDuration, fmtTime, isoDay } from "@/lib/time";

const wide = useMediaQuery("(min-width: 768px)");
const route = useRoute();
const router = useRouter();
const day = reactive(dayOf(route.query));
const state = reactive({ rows: [], depots: [], loading: true, error: "" });

onMounted(async () => {
	state.depots = await call("routewise.api.board.depots", {}, { get: true }).catch(() => []);
	load();
});
watch(day, () => {
	router.replace({ query: { ...route.query, date: day.date, depot: day.depot } });
	load();
});

async function load() {
	state.loading = true;
	state.error = "";
	try {
		state.rows = await call(
			"routewise.api.jobs.list_technicians",
			{ date: day.date, depot: day.depot || undefined },
			{ get: true }
		);
	} catch (e) {
		state.error = e.message;
	} finally {
		state.loading = false;
	}
}

const depotOptions = computed(() => [
	{ label: "All depots", onClick: () => (day.depot = "") },
	...state.depots.map((d) => ({ label: d.name, onClick: () => (day.depot = d.name) })),
]);
const columns = {
	base: ["minmax(0,1fr)"],
	md: ["minmax(0,1fr)", "minmax(0,16rem)", "9.5rem", "3.5rem", "12rem"],
};
const today = isoDay(new Date());
const pct = (load) => Math.round(load * 100);
const hours = (t) => (t.work_start ? `${fmtTime(t.work_start)}–${fmtTime(t.work_end)}` : "—");
const openNew = () => window.open("/desk/technician/new", "_blank");
const dispatchOf = (t) => ({
	path: "/dispatch",
	query: { date: day.date, depot: t.depot, tech: t.name },
});
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Technicians' }]" class="max-sm:hidden" />
		<div class="flex items-center gap-1 sm:ml-3">
			<Tooltip text="Previous day">
				<Button
					variant="ghost"
					icon="lucide-chevron-left"
					aria-label="Previous day"
					@click="day.date = addDays(day.date, -1)"
				/>
			</Tooltip>
			<Button
				variant="ghost"
				:label="
					day.date === today && wide
						? `Today, ${fmtDay(day.date, { day: 'numeric', month: 'short' })}`
						: fmtDay(day.date)
				"
				@click="day.date = today"
			/>
			<Tooltip text="Next day">
				<Button
					variant="ghost"
					icon="lucide-chevron-right"
					aria-label="Next day"
					@click="day.date = addDays(day.date, 1)"
				/>
			</Tooltip>
			<Dropdown v-if="state.depots.length > 1" :options="depotOptions">
				<Button
					v-if="wide"
					variant="ghost"
					icon-left="lucide-warehouse"
					:label="day.depot || 'All depots'"
					icon-right="lucide-chevron-down"
				/>
				<Button
					v-else
					variant="ghost"
					icon="lucide-warehouse"
					:aria-label="`Depot: ${day.depot || 'All depots'}`"
				/>
			</Dropdown>
		</div>
		<Button
			v-if="wide"
			variant="solid"
			theme="gray"
			icon-left="lucide-plus"
			label="New technician"
			class="ml-auto"
			@click="openNew"
		/>
		<Button
			v-else
			variant="solid"
			theme="gray"
			icon="lucide-plus"
			aria-label="New technician"
			class="ml-auto"
			@click="openNew"
		/>
	</PageHeader>

	<div class="px-3 pb-10 pt-5 sm:px-5">
		<div
			v-if="state.error"
			class="flex items-center gap-2 rounded-5 bg-surface-red-2 p-3 text-base text-ink-red-6"
			role="alert"
		>
			<span class="lucide-triangle-alert size-4" aria-hidden="true" />
			<span class="flex-1">{{ state.error }}</span>
			<Button label="Try again" @click="load" />
		</div>
		<div v-else-if="state.loading && !state.rows.length" class="space-y-2" aria-busy="true">
			<div v-for="i in 6" :key="i" class="h-12 animate-pulse rounded-4 bg-surface-gray-2" />
		</div>
		<List v-else-if="state.rows.length" :columns="columns" :row-height="56">
			<ListHeader v-if="wide">
				<ListHeaderCell>Technician</ListHeaderCell>
				<ListHeaderCell>Skills</ListHeaderCell>
				<ListHeaderCell>Hours</ListHeaderCell>
				<ListHeaderCell class="justify-end">Jobs</ListHeaderCell>
				<ListHeaderCell class="pl-5">Day</ListHeaderCell>
			</ListHeader>
			<ListRows :items="state.rows" v-slot="{ item }">
				<ListRow :route="item.route ? dispatchOf(item) : undefined">
					<ListCell>
						<div
							class="flex min-w-0 items-center gap-3"
							:class="!item.active && 'opacity-60'"
						>
							<span class="relative shrink-0">
								<Avatar :label="item.technician_name" size="lg" />
								<span
									v-if="item.color"
									class="absolute -bottom-0.5 -right-0.5 size-2.5 rounded-full ring-2 ring-surface-base"
									:style="{ background: item.color }"
									aria-hidden="true"
								/>
							</span>
							<div class="min-w-0">
								<div class="flex items-center gap-2">
									<span class="truncate text-base text-ink-gray-8">{{
										item.technician_name
									}}</span>
									<Badge v-if="!item.active" label="Inactive" variant="subtle" />
									<Badge
										v-if="!item.user"
										label="No app login"
										theme="amber"
										variant="subtle"
										class="max-md:hidden"
									/>
								</div>
								<div class="mt-1 truncate text-sm text-ink-gray-5">
									<template v-if="!wide && item.route">
										<span
											:class="
												item.route.overtime_min ? 'text-ink-red-5' : ''
											"
											>{{ item.route.jobs }} jobs ·
											{{ pct(item.route.load) }}%</span
										>
										·
									</template>
									{{
										[item.depot, item.vehicle_type]
											.filter(Boolean)
											.join(" · ") || item.name
									}}
								</div>
							</div>
						</div>
					</ListCell>
					<ListCell class="max-md:hidden">
						<div class="flex min-w-0 gap-1 overflow-hidden">
							<Badge
								v-for="s in item.skills.slice(0, 2)"
								:key="s"
								:label="s"
								variant="outline"
								class="min-w-0 shrink"
							/>
							<Tooltip
								v-if="item.skills.length > 2"
								:text="item.skills.slice(2).join(', ')"
							>
								<Badge
									:label="`+${item.skills.length - 2}`"
									variant="outline"
									class="shrink-0"
								/>
							</Tooltip>
						</div>
					</ListCell>
					<ListCell class="max-md:hidden">
						<span class="text-sm tabular-nums text-ink-gray-7">{{ hours(item) }}</span>
					</ListCell>
					<ListCell class="justify-end max-md:hidden">
						<span class="text-sm tabular-nums text-ink-gray-7">{{
							item.route ? item.route.jobs : "—"
						}}</span>
					</ListCell>
					<ListCell class="pl-5 max-md:hidden">
						<Tooltip
							v-if="item.route"
							:text="`${fmtTime(item.route.start_time)}–${fmtTime(
								item.route.end_time
							)} · ${fmtDuration(item.route.drive_min)} driving · ${
								item.route.status
							}`"
						>
							<div class="flex w-full items-center gap-2">
								<Progress
									:value="Math.min(100, pct(item.route.load))"
									size="sm"
									class="flex-1"
								/>
								<span
									class="w-14 text-right text-xs tabular-nums"
									:class="
										item.route.overtime_min
											? 'text-ink-red-5'
											: 'text-ink-gray-5'
									"
								>
									{{
										item.route.overtime_min
											? `+${fmtDuration(item.route.overtime_min)}`
											: `${pct(item.route.load)}%`
									}}
								</span>
							</div>
						</Tooltip>
						<span v-else class="text-sm text-ink-gray-4">No route</span>
					</ListCell>
				</ListRow>
			</ListRows>
		</List>
		<div v-else class="flex flex-col items-center gap-3 py-16 text-center">
			<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
				<span class="lucide-users size-6" aria-hidden="true" />
			</div>
			<p class="text-base-medium text-ink-gray-8">No technicians yet</p>
			<Button
				variant="solid"
				theme="gray"
				icon-left="lucide-plus"
				label="New technician"
				class="mt-1"
				@click="openNew"
			/>
		</div>
	</div>
</template>
