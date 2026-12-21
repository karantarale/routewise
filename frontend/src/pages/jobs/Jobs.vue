<script setup>
// The day's service jobs as a list: who does each one, when, and how it is going.
import {
	Avatar,
	Badge,
	Breadcrumbs,
	Button,
	Dropdown,
	PageHeader,
	TabButtons,
	TextInput,
	Tooltip,
} from "frappe-ui";
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from "frappe-ui/list";
import { useMediaQuery } from "@vueuse/core";
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import PriorityLabel from "@/components/PriorityLabel.vue";
import { call } from "@/lib/api";
import { statusTheme } from "@/lib/colors";
import { dayOf } from "@/lib/day";
import { addDays, fmtDay, fmtDuration, fmtTime, isoDay } from "@/lib/time";

const wide = useMediaQuery("(min-width: 768px)");
const route = useRoute();
const router = useRouter();
const day = reactive(dayOf(route.query));
const state = reactive({
	jobs: [],
	technicians: [],
	plan: null,
	depots: [],
	loading: true,
	error: "",
});

const scope = ref("all");
const search = ref("");
const priority = ref("");
const tech = ref("");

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
		Object.assign(
			state,
			await call(
				"routewise.api.jobs.list_jobs",
				{ date: day.date, depot: day.depot || undefined },
				{ get: true }
			)
		);
	} catch (e) {
		state.error = e.message;
	} finally {
		state.loading = false;
	}
}

const FINISHED = ["Done", "Could not do"];
const SCOPES = {
	all: () => true,
	np: (j) => j.live === "Not planned",
	open: (j) => !FINISHED.includes(j.live),
};
const counts = computed(() =>
	Object.fromEntries(Object.entries(SCOPES).map(([k, f]) => [k, state.jobs.filter(f).length]))
);
const scopes = [
	{ label: "All", value: "all" },
	{ label: "Not planned", value: "np" },
	{ label: "Open", value: "open" },
];

const rows = computed(() => {
	const q = search.value.trim().toLowerCase();
	return state.jobs
		.filter(SCOPES[scope.value])
		.filter((j) => !priority.value || j.priority === priority.value)
		.filter((j) => !tech.value || j.technician === tech.value)
		.filter(
			(j) =>
				!q ||
				`${j.customer_name} ${j.name} ${j.job_type} ${j.address_text}`
					.toLowerCase()
					.includes(q)
		)
		.sort(
			(a, b) =>
				(a.arrive || "99").localeCompare(b.arrive || "99") || a.name.localeCompare(b.name)
		);
});
const filtered = computed(() => !!(priority.value || tech.value || search.value));
const clear = () => {
	priority.value = tech.value = search.value = "";
};

const techName = computed(
	() => state.technicians.find((t) => t.name === tech.value)?.technician_name
);
const priorityOptions = ["Urgent", "High", "Normal", "Low"].map((p) => ({
	label: p,
	onClick: () => (priority.value = p),
}));
const techOptions = computed(() =>
	state.technicians.map((t) => ({
		label: t.technician_name,
		onClick: () => (tech.value = t.name),
	}))
);
const depotOptions = computed(() => [
	{ label: "All depots", onClick: () => (day.depot = "") },
	...state.depots.map((d) => ({ label: d.name, onClick: () => (day.depot = d.name) })),
]);

const columns = {
	base: ["minmax(0,1fr)"],
	md: ["minmax(0,1fr)", "11rem", "5.5rem", "7rem", "7.5rem"],
};
const today = isoDay(new Date());
const openNewJob = () => window.open(`/desk/service-job/new?job_date=${day.date}`, "_blank");
const openDispatch = () => router.push({ path: "/dispatch", query: { date: day.date } });
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Service jobs' }]" class="max-sm:hidden" />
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
				class="tabular-nums"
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
		<div class="ml-auto flex items-center gap-2">
			<Button
				icon-left="lucide-route"
				label="Dispatch"
				class="max-sm:hidden"
				@click="openDispatch"
			/>
			<Button
				v-if="wide"
				variant="solid"
				theme="gray"
				icon-left="lucide-plus"
				label="New job"
				@click="openNewJob"
			/>
			<Button
				v-else
				variant="solid"
				theme="gray"
				icon="lucide-plus"
				aria-label="New job"
				@click="openNewJob"
			/>
		</div>
	</PageHeader>

	<div class="px-3 pb-10 sm:px-5">
		<div class="flex flex-wrap items-center gap-2 pt-5">
			<TabButtons v-model="scope" :options="scopes">
				<template #suffix="{ button }">
					<span class="ml-1.5 tabular-nums text-ink-gray-5">{{
						counts[button.value]
					}}</span>
				</template>
			</TabButtons>
			<div class="w-56 shrink-0 max-md:order-first max-md:w-full">
				<TextInput
					v-model="search"
					type="search"
					placeholder="Search jobs"
					aria-label="Search jobs"
				>
					<template #prefix
						><span class="lucide-search size-4 text-ink-gray-5" aria-hidden="true"
					/></template>
				</TextInput>
			</div>
			<Dropdown :options="priorityOptions">
				<Button
					variant="subtle"
					icon-left="lucide-signal-high"
					:label="priority || 'Priority'"
					icon-right="lucide-chevron-down"
				/>
			</Dropdown>
			<Dropdown v-if="techOptions.length" :options="techOptions">
				<Button
					variant="subtle"
					icon-left="lucide-user"
					:label="techName || 'Technician'"
					icon-right="lucide-chevron-down"
				/>
			</Dropdown>
			<Button v-if="filtered" variant="ghost" label="Clear filters" @click="clear" />
		</div>

		<div
			v-if="state.error"
			class="mt-4 flex items-center gap-2 rounded-5 bg-surface-red-2 p-3 text-base text-ink-red-6"
			role="alert"
		>
			<span class="lucide-triangle-alert size-4" aria-hidden="true" />
			<span class="flex-1">{{ state.error }}</span>
			<Button label="Try again" @click="load" />
		</div>

		<div v-else class="mt-4">
			<div v-if="state.loading && !state.jobs.length" class="space-y-2" aria-busy="true">
				<div
					v-for="i in 6"
					:key="i"
					class="h-12 animate-pulse rounded-4 bg-surface-gray-2"
				/>
			</div>
			<List v-else-if="rows.length" :columns="columns" :row-height="wide ? 56 : 92">
				<ListHeader v-if="wide">
					<ListHeaderCell>Job</ListHeaderCell>
					<ListHeaderCell>Technician</ListHeaderCell>
					<ListHeaderCell class="justify-end">Arrive</ListHeaderCell>
					<ListHeaderCell class="pl-5">Priority</ListHeaderCell>
					<ListHeaderCell>Status</ListHeaderCell>
				</ListHeader>
				<ListRows :items="rows" v-slot="{ item }">
					<ListRow
						:route="{
							path: `/jobs/${item.name}`,
							query: { date: day.date, depot: day.depot },
						}"
					>
						<ListCell>
							<div class="min-w-0 flex-1">
								<div
									class="truncate"
									:class="
										item.priority === 'Urgent' && !FINISHED.includes(item.live)
											? 'text-base-semibold text-ink-gray-9'
											: 'text-base text-ink-gray-8'
									"
								>
									{{ item.customer_name || item.customer || item.name }}
								</div>
								<div class="mt-1 truncate text-sm text-ink-gray-5">
									{{ item.name
									}}<template v-if="item.job_type">
										· {{ item.job_type }}</template
									>
									· {{ fmtDuration(item.duration_min)
									}}<template v-if="item.address_text">
										· {{ item.address_text }}</template
									>
								</div>
								<div class="mt-1.5 flex items-center gap-2 md:hidden">
									<Badge
										:label="item.live"
										:theme="statusTheme(item.live)"
										variant="subtle"
									/>
									<span class="truncate text-sm text-ink-gray-5">{{
										item.technician_name || "No technician"
									}}</span>
									<span
										v-if="item.arrive"
										class="ml-auto text-sm tabular-nums text-ink-gray-5"
										>{{ fmtTime(item.arrive) }}</span
									>
								</div>
							</div>
						</ListCell>
						<ListCell class="max-md:hidden">
							<span v-if="item.technician" class="flex min-w-0 items-center gap-2">
								<Avatar :label="item.technician_name" size="sm" />
								<span class="truncate text-base text-ink-gray-7">{{
									item.technician_name
								}}</span>
							</span>
							<span v-else class="flex items-center gap-2 text-base text-ink-gray-4">
								<span
									class="size-5 rounded-full border border-dashed border-outline-gray-3"
									aria-hidden="true"
								/>—
							</span>
						</ListCell>
						<ListCell class="justify-end max-md:hidden">
							<span
								class="text-sm tabular-nums"
								:class="item.late_min > 0 ? 'text-ink-red-5' : 'text-ink-gray-5'"
								>{{ item.arrive ? fmtTime(item.arrive) : "—" }}</span
							>
						</ListCell>
						<ListCell class="pl-5 max-md:hidden"
							><PriorityLabel :priority="item.priority"
						/></ListCell>
						<ListCell class="max-md:hidden">
							<Badge
								:label="item.live"
								:theme="statusTheme(item.live)"
								variant="subtle"
							/>
						</ListCell>
					</ListRow>
				</ListRows>
			</List>

			<div v-else class="flex flex-col items-center gap-3 py-16 text-center">
				<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
					<span
						class="size-6"
						:class="filtered || scope !== 'all' ? 'lucide-search-x' : 'lucide-wrench'"
						aria-hidden="true"
					/>
				</div>
				<template v-if="filtered || scope !== 'all'">
					<p class="text-base-medium text-ink-gray-8">No jobs match</p>
					<Button
						label="Show all jobs"
						class="mt-1"
						@click="
							clear();
							scope = 'all';
						"
					/>
				</template>
				<template v-else>
					<p class="text-base-medium text-ink-gray-8">No service jobs for this day</p>
					<p class="text-sm text-ink-gray-5">
						Jobs also come from each item line of a submitted Sales Order.
					</p>
					<Button
						variant="solid"
						theme="gray"
						icon-left="lucide-plus"
						label="New job"
						class="mt-1"
						@click="openNewJob"
					/>
				</template>
			</div>
		</div>
	</div>
</template>
