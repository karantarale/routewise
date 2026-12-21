<script setup>
// Planned against actual for a range of days. Numbers come from published routes only.
import { Breadcrumbs, Button, Dropdown, PageHeader, TabButtons } from "frappe-ui";
import { BarChart, LineChart } from "frappe-ui/charts";
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from "frappe-ui/list";
import { computed, onMounted, reactive, watch } from "vue";
import { call } from "@/lib/api";
import { boot } from "@/lib/boot";
import { addDays, fmtDay, fmtDist, fmtDuration, isoDay } from "@/lib/time";

const RANGES = [
	{ value: "7", label: "7 days" },
	{ value: "30", label: "30 days" },
	{ value: "90", label: "90 days" },
];
const state = reactive({
	days: "30",
	depot: "",
	depots: [],
	data: null,
	loading: true,
	error: "",
});

onMounted(async () => {
	state.depots = await call("routewise.api.board.depots", {}, { get: true }).catch(() => []);
	load();
});
watch(() => [state.days, state.depot], load);

async function load() {
	state.loading = true;
	state.error = "";
	const end = isoDay(new Date());
	try {
		state.data = await call(
			"routewise.api.insights.summary",
			{
				start: addDays(end, 1 - Number(state.days)),
				end,
				depot: state.depot || undefined,
			},
			{ get: true }
		);
	} catch (e) {
		state.error = e.message;
	} finally {
		state.loading = false;
	}
}

const depotOptions = computed(() => [
	{ label: "All depots", onClick: () => (state.depot = "") },
	...state.depots.map((d) => ({ label: d.name, onClick: () => (state.depot = d.name) })),
]);

const totals = computed(() => state.data?.totals);
const pct = (v) => (v == null ? "–" : `${v}%`);
const tiles = computed(() => {
	const t = totals.value;
	if (!t) return [];
	return [
		{
			label: "Jobs done",
			value: `${t.done}`,
			note: `of ${t.jobs} · ${pct(t.completion_pct)}`,
		},
		{
			label: "On time",
			value: pct(t.on_time_pct),
			note: t.timed ? `${t.timed} arrivals recorded` : "No arrivals yet",
		},
		{
			label: "Could not do",
			value: `${t.failed}`,
			note: t.jobs ? `${Math.round((100 * t.failed) / t.jobs)}% of jobs` : "",
			bad: t.failed > 0,
		},
		{
			label: "Driving per job",
			value: fmtDuration(t.drive_min_per_job),
			note: `${fmtDist(t.drive_km)} in total`,
		},
		{ label: "Jobs per route", value: `${t.jobs_per_route}`, note: `${t.routes} routes` },
		{
			label: "Overtime",
			value: fmtDuration(t.overtime_min),
			note: "planned",
			bad: t.overtime_min > 0,
		},
	];
});
// Every day of the range, also the days without a route, so the chart reads as a calendar.
const days = computed(() => {
	if (!state.data) return [];
	const known = Object.fromEntries(state.data.days.map((d) => [d.date, d]));
	const out = [];
	for (let day = state.data.start; day <= state.data.end; day = addDays(day, 1)) {
		const d = known[day] || { jobs: 0, done: 0, failed: 0 };
		out.push({
			day: fmtDay(day, { day: "numeric", month: "short" }),
			Done: d.done,
			"Could not do": d.failed,
			Open: Math.max(0, d.jobs - d.done - d.failed),
			"On time %": d.on_time_pct ?? null,
		});
	}
	return out;
});
const hasOnTime = computed(() => days.value.filter((d) => d["On time %"] != null).length > 1);
const technicians = computed(() =>
	[...(state.data?.technicians || [])]
		.sort((a, b) => b.jobs - a.jobs)
		.map((t) => ({ name: t.technician, ...t }))
);
const columns = {
	base: ["minmax(0,1fr)", "4rem", "5rem"],
	md: ["minmax(0,1fr)", "4rem", "4rem", "4rem", "6rem", "5rem", "6rem", "5rem"],
};
const empty = computed(() => !state.loading && !state.error && !totals.value?.jobs);
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Insights' }]" />
		<div class="ml-auto flex items-center gap-2">
			<Dropdown v-if="state.depots.length > 1" :options="depotOptions" align="end">
				<Button
					variant="subtle"
					icon-left="lucide-warehouse"
					:label="state.depot || 'All depots'"
					icon-right="lucide-chevron-down"
					class="max-sm:hidden"
				/>
			</Dropdown>
			<TabButtons v-model="state.days" :options="RANGES" />
		</div>
	</PageHeader>

	<div class="h-full overflow-y-auto">
		<div class="mx-auto max-w-4xl space-y-6 px-3 pb-10 pt-5 sm:px-5">
			<div
				v-if="state.error"
				class="flex items-center gap-2 rounded-5 bg-surface-red-2 px-4 py-3 text-base text-ink-red-6"
				role="alert"
			>
				<span class="lucide-triangle-alert size-4 shrink-0" aria-hidden="true" />
				{{ state.error }}
				<Button label="Retry" class="ml-auto" @click="load" />
			</div>

			<div v-else-if="empty" class="flex flex-col items-center gap-3 py-16 text-center">
				<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
					<span class="lucide-chart-column size-6" aria-hidden="true" />
				</div>
				<p class="text-base-medium text-ink-gray-8">Nothing published in this range</p>
				<p class="max-w-sm text-p-sm text-ink-gray-5">
					Insights count the routes you publish and what technicians record in the app.
				</p>
				<div class="mt-2 flex gap-2">
					<Button
						v-if="state.days !== '90'"
						label="Show 90 days"
						@click="state.days = '90'"
					/>
					<Button
						variant="solid"
						theme="gray"
						icon-left="lucide-route"
						label="Open Dispatch"
						@click="$router.push('/dispatch')"
					/>
				</div>
			</div>

			<template v-else-if="totals">
				<dl
					class="grid grid-cols-2 gap-y-4 sm:grid-cols-3 lg:flex lg:divide-x lg:divide-outline-gray-2"
					:class="state.loading && 'opacity-60'"
				>
					<div
						v-for="(t, i) in tiles"
						:key="t.label"
						class="min-w-0 lg:flex-1"
						:class="i ? 'lg:px-4' : 'lg:pr-4'"
					>
						<dt class="text-sm text-ink-gray-5">{{ t.label }}</dt>
						<dd
							class="mt-1 text-2xl font-semibold tabular-nums"
							:class="t.bad ? 'text-ink-red-5' : 'text-ink-gray-9'"
						>
							{{ t.value }}
						</dd>
						<dd class="mt-1 truncate text-xs tabular-nums text-ink-gray-5">
							{{ t.note }}
						</dd>
					</div>
				</dl>

				<section class="rounded-5 border border-outline-gray-1 p-4">
					<h2 class="text-base-semibold text-ink-gray-8">Jobs per day</h2>
					<div class="mt-2 h-64">
						<BarChart
							:data="days"
							x="day"
							:y="['Done', 'Could not do', 'Open']"
							stacked
						/>
					</div>
				</section>

				<section v-if="hasOnTime" class="rounded-5 border border-outline-gray-1 p-4">
					<h2 class="text-base-semibold text-ink-gray-8">On time</h2>
					<div class="mt-2 h-52">
						<LineChart :data="days" x="day" y="On time %" />
					</div>
				</section>

				<section>
					<h2 class="mb-2 text-base-semibold text-ink-gray-8">By technician</h2>
					<List :columns="columns" :row-height="44">
						<ListHeader>
							<ListHeaderCell>Technician</ListHeaderCell>
							<ListHeaderCell class="justify-end max-md:hidden"
								>Routes</ListHeaderCell
							>
							<ListHeaderCell class="justify-end">Jobs</ListHeaderCell>
							<ListHeaderCell class="justify-end max-md:hidden">Done</ListHeaderCell>
							<ListHeaderCell class="justify-end max-md:hidden"
								>Could not do</ListHeaderCell
							>
							<ListHeaderCell class="justify-end">On time</ListHeaderCell>
							<ListHeaderCell class="justify-end max-md:hidden"
								>Driving</ListHeaderCell
							>
							<ListHeaderCell class="justify-end max-md:hidden">{{
								boot.units === "mi" ? "Miles" : "Km"
							}}</ListHeaderCell>
						</ListHeader>
						<ListRows v-slot="{ item }" :items="technicians">
							<ListRow>
								<ListCell
									><span class="truncate text-base text-ink-gray-8">{{
										item.technician
									}}</span></ListCell
								>
								<ListCell class="justify-end max-md:hidden"
									><span class="text-sm tabular-nums text-ink-gray-7">{{
										item.routes
									}}</span></ListCell
								>
								<ListCell class="justify-end"
									><span class="text-sm tabular-nums text-ink-gray-7">{{
										item.jobs
									}}</span></ListCell
								>
								<ListCell class="justify-end max-md:hidden"
									><span class="text-sm tabular-nums text-ink-gray-7">{{
										item.done
									}}</span></ListCell
								>
								<ListCell class="justify-end max-md:hidden"
									><span
										class="text-sm tabular-nums"
										:class="item.failed ? 'text-ink-red-5' : 'text-ink-gray-7'"
										>{{ item.failed }}</span
									></ListCell
								>
								<ListCell class="justify-end"
									><span class="text-sm tabular-nums text-ink-gray-7">{{
										pct(item.on_time_pct)
									}}</span></ListCell
								>
								<ListCell class="justify-end max-md:hidden"
									><span class="text-sm tabular-nums text-ink-gray-7">{{
										fmtDuration(item.drive_min)
									}}</span></ListCell
								>
								<ListCell class="justify-end max-md:hidden"
									><span class="text-sm tabular-nums text-ink-gray-7">{{
										fmtDist(item.drive_km).replace(/ (km|mi)$/, "")
									}}</span></ListCell
								>
							</ListRow>
						</ListRows>
					</List>
					<p class="mt-3 text-xs text-ink-gray-5">
						On time: the technician tapped "I have arrived" no more than 15 minutes
						after the planned arrival.
					</p>
				</section>
			</template>

			<div v-else class="space-y-6" aria-busy="true">
				<div class="h-16 animate-pulse rounded-5 bg-surface-gray-2" />
				<div class="h-72 animate-pulse rounded-5 bg-surface-gray-2" />
			</div>
		</div>
	</div>
</template>
