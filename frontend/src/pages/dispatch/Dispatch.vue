<script setup>
import { Button, Dialog, Switch, TabButtons, Tooltip, toast } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { call } from "@/lib/api";
import { boot } from "@/lib/boot";
import { socketState } from "@/lib/socket";
import { addDays, fmtTime, toSec } from "@/lib/time";
import { usePlan } from "@/stores/plan";
import ComparePlans from "@/components/ComparePlans.vue";
import DayStrip from "@/components/DayStrip.vue";
import DispatchToolbar from "@/components/DispatchToolbar.vue";
import JobCard from "@/components/JobCard.vue";
import KpiBar from "@/components/KpiBar.vue";
import NotPlannedPanel from "@/components/NotPlannedPanel.vue";
import RouteMap from "@/components/RouteMap.vue";
import TechnicianRail from "@/components/TechnicianRail.vue";
import Timeline from "@/components/Timeline.vue";

const store = usePlan();
const { state, jobIndex, colors } = store;

const mapRef = ref(null);
const query = ref("");
const fullMap = ref(false);
const narrow = ref(window.innerWidth < 1180);
const tab = ref("map"); // phone layout shows one pane at a time
const showTimeline = ref(true),
	tallTimeline = ref(false),
	showDays = ref(window.innerWidth >= 1024);
const showKeys = ref(false);
const snack = ref(null);
const forceOffer = ref(null);
let snackTimer;

const onResize = () => {
	narrow.value = window.innerWidth < 1180;
};
onMounted(async () => {
	await store.init();
	window.addEventListener("keydown", onKey);
	window.addEventListener("resize", onResize);
});
onBeforeUnmount(() => {
	store.stop();
	window.removeEventListener("keydown", onKey);
	window.removeEventListener("resize", onResize);
});

const hasRoutes = computed(() => state.routes.length > 0);
const working = computed(() => state.busy || state.weekRun);
const readonly = computed(() => working.value);
const notPlanned = computed(() => {
	const known = new Set(state.notPlanned.map((n) => n.job));
	const fresh = store.unplannedJobs.value
		.filter((j) => !known.has(j.name))
		.map((j) => ({
			job: j.name,
			reason: "NEW",
			detail: hasRoutes.value
				? "Added after the last plan."
				: "Click Plan day to give it a place.",
		}));
	return [
		...state.notPlanned.filter((n) => store.unplannedJobs.value.some((j) => j.name === n.job)),
		...fresh,
	];
});
const open = computed(() => state.openJob);
const openJobData = computed(() => jobIndex.value[open.value]);
const openStop = computed(() =>
	state.routes.flatMap((r) => r.stops).find((s) => s.job === open.value)
);
const openTech = computed(
	() => state.routes.find((r) => r.stops.some((s) => s.job === open.value))?.technician
);
// The scrubber shows the plan at a time of day. Without it the map shows where the technicians are now.
const positions = computed(() =>
	state.scrubSec == null ? store.livePositions.value : store.positionsAt(state.scrubSec)
);
const empty = computed(() => !state.loading && state.plan && !state.jobs.length);

// ---- edits ----
async function drop({ job, tech, position }) {
	const jobs = state.selected.has(job) && state.selected.size > 1 ? [...state.selected] : [job];
	if (tech === null) return afterEdit(await store.remove(jobs));
	const r = await store.move(jobs, tech, position);
	if (!r && boot.isManager && state.lastBlocked?.length)
		forceOffer.value = { jobs, tech, position };
	afterEdit(r);
}
const put = (n) => drop({ job: n.job, tech: n.hint_technician, position: n.hint_position });
const lock = (job, locked) =>
	store.setLocked(state.selected.has(job) ? [...state.selected] : [job], locked).then(afterEdit);
async function force() {
	const f = forceOffer.value;
	forceOffer.value = null;
	afterEdit(await store.move(f.jobs, f.tech, f.position, true));
}
function afterEdit(r) {
	if (!r) return;
	state.selected = new Set();
	clearTimeout(snackTimer);
	snack.value = state.lastResult;
	snackTimer = setTimeout(() => (snack.value = null), 7000);
}
const undo = async () => afterEdit(await store.undo());
const redo = async () => afterEdit(await store.redo());

async function setStyle(style) {
	try {
		await call("routewise.api.plan.set_style", { plan: state.plan.name, style });
		await store.load();
		if (hasRoutes.value) toast.info("Style saved. Click Re-plan to apply it.");
	} catch (e) {
		toast.error(e.message);
	}
}

function search() {
	const q = query.value.trim().toLowerCase();
	if (!q) return;
	const hit = state.jobs.find(
		(j) =>
			j.name.toLowerCase().includes(q) || (j.customer_name || "").toLowerCase().includes(q)
	);
	if (!hit) return toast.error("No job matches that search.");
	state.openJob = hit.name;
}

function onSelectBox(ids) {
	state.selected = new Set(ids);
	if (ids.length)
		toast.info(
			`${ids.length} job${
				ids.length > 1 ? "s" : ""
			} selected. Drag one onto a route, or use Move to.`
		);
}

function fixAddress(n) {
	const job = jobIndex.value[n.job];
	window.open(
		job?.address ? `/desk/address/${job.address}` : `/desk/service-job/${n.job}`,
		"_blank"
	);
}

// ---- keyboard ----
function onKey(e) {
	const tag = e.target.tagName;
	if (["INPUT", "SELECT", "TEXTAREA"].includes(tag)) {
		if (e.key === "Escape") e.target.blur();
		return;
	}
	const k = e.key.toLowerCase();
	if ((e.ctrlKey || e.metaKey) && k === "z") {
		e.preventDefault();
		return e.shiftKey ? redo() : undo();
	}
	if (e.ctrlKey || e.metaKey || e.altKey) return;
	if (e.key === "ArrowLeft") store.setDay(addDays(state.date, -1));
	else if (e.key === "ArrowRight") store.setDay(addDays(state.date, 1));
	else if (k === "/") {
		e.preventDefault();
		document.getElementById("rw-search")?.focus();
	} else if (k === "p" && !hasRoutes.value && !empty.value) store.run("full");
	else if (k === "r" && hasRoutes.value) store.run("replan");
	else if (k === "f") fullMap.value = !fullMap.value;
	else if (k === "?") showKeys.value = !showKeys.value;
	else if (e.key === "Escape") {
		state.openJob = "";
		state.focusTech = "";
		state.selected = new Set();
		state.scrubSec = null;
	}
}
watch([fullMap, showTimeline, tallTimeline, narrow, tab], () =>
	setTimeout(() => mapRef.value?.resize(), 80)
);
// The first routes of a day bring the timeline in, so the map is smaller: show every route again.
watch(hasRoutes, (now) => {
	if (now)
		setTimeout(() => {
			mapRef.value?.resize();
			mapRef.value?.fit();
		}, 150);
});
// A job opened from a list should be seen on the map
watch(
	() => state.openJob,
	(j) => {
		if (j && narrow.value && tab.value !== "map") tab.value = "map";
	}
);
const tabs = computed(() => [
	{ value: "map", label: "Map" },
	{ value: "techs", label: "Technicians" },
	{ value: "np", label: `Not planned ${notPlanned.value.length}` },
	...(hasRoutes.value ? [{ value: "timeline", label: "Timeline" }] : []),
]);

const scrubOn = computed({
	get: () => state.scrubSec != null,
	set: (on) => (state.scrubSec = on ? toSec("10:00") : null),
});
const openNewJob = () => window.open(`/desk/service-job/new?job_date=${state.date}`, "_blank");
const SHORTCUTS = [
	["←  →", "Previous or next day"],
	["/", "Search jobs"],
	["P", "Plan the day"],
	["R", "Re-plan, keep locked jobs"],
	["F", "Full map"],
	["Ctrl Z", "Undo"],
	["Ctrl Shift Z", "Redo"],
	["Shift drag", "Select jobs on the map"],
	["Esc", "Clear focus and selection"],
];
</script>

<template>
	<div class="flex h-full min-h-0 flex-col">
		<template v-if="!fullMap">
			<DispatchToolbar
				v-model:query="query"
				:date="state.date"
				:depot="state.depot"
				:depots="state.depots"
				:plan="state.plan"
				:busy="working"
				:has-routes="hasRoutes"
				:no-jobs="empty"
				:narrow="narrow"
				:show-days="showDays"
				:show-timeline="showTimeline"
				:plannable="store.plannableDays.value.length"
				@day="(n) => store.setDay(addDays(state.date, n))"
				@depot="
					(d) => {
						state.depot = d;
						store.openDay();
					}
				"
				@style="setStyle"
				@run="store.run"
				@cancel="store.cancel"
				@publish="store.publish"
				@undo="undo"
				@redo="redo"
				@unlock="store.unlockAll"
				@search="search"
				@shortcuts="showKeys = true"
				@toggle-days="showDays = !showDays"
				@toggle-timeline="showTimeline = !showTimeline"
				@plan-days="store.planOtherDays"
				@redraw="store.redrawRoads"
				@compare="store.openCompare"
				@plan-week="store.planWeek"
			/>
			<DayStrip
				v-if="showDays && state.stripStart"
				:days="state.days"
				:current="state.date"
				:start="state.stripStart"
				:cols="narrow ? 7 : 14"
				@pick="store.setDay"
				@shift="store.setStripStart"
			/>
			<KpiBar
				:plan="state.plan"
				:progress="state.progress"
				:busy="working"
				:traffic="state.traffic"
			/>
			<div
				v-if="narrow"
				class="shrink-0 overflow-x-auto border-b border-outline-gray-1 p-2"
				aria-label="Dispatch panes"
			>
				<TabButtons v-model="tab" :options="tabs" />
			</div>
		</template>

		<div
			v-if="state.error && !state.plan"
			class="flex flex-1 flex-col items-center justify-center gap-3 px-4 text-center"
			role="alert"
		>
			<div class="rounded-full bg-surface-red-2 p-3 text-ink-red-5">
				<span class="lucide-triangle-alert size-6" aria-hidden="true" />
			</div>
			<p class="text-base-medium text-ink-gray-8">The board could not be loaded</p>
			<p class="max-w-md text-p-sm text-ink-gray-5">{{ state.error }}</p>
			<Button
				label="Retry"
				icon-left="lucide-refresh-cw"
				class="mt-2"
				:loading="state.loading"
				@click="state.depots.length ? store.openDay() : store.init()"
			/>
		</div>

		<div
			v-else-if="!state.depots.length && !state.loading"
			class="flex flex-1 flex-col items-center justify-center gap-3 px-4 text-center"
		>
			<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
				<span class="lucide-warehouse size-6" aria-hidden="true" />
			</div>
			<p class="text-base-medium text-ink-gray-8">Set up your first depot</p>
			<p class="max-w-sm text-p-sm text-ink-gray-5">
				Technicians start and end their day at a depot. The guided setup takes about 15
				minutes.
			</p>
			<Button
				variant="solid"
				theme="gray"
				icon-left="lucide-list-checks"
				label="Open guided setup"
				class="mt-2"
				@click="$router.push('/setup')"
			/>
		</div>

		<div v-else class="flex min-h-0 flex-1">
			<aside
				v-if="!fullMap && (narrow ? tab === 'techs' : true)"
				class="shrink-0 overflow-hidden border-outline-gray-1"
				:class="narrow ? 'w-full' : 'w-[19rem] border-r xl:w-[21rem]'"
			>
				<TechnicianRail
					:technicians="state.technicians"
					:routes="state.routes"
					:colors="colors"
					:jobs="jobIndex"
					:focus-tech="state.focusTech"
					:open-job="state.openJob"
					:hover-job="state.hoverJob"
					:readonly="readonly"
					@focus="(t) => (state.focusTech = t)"
					@open-job="(j) => (state.openJob = j)"
					@drop="drop"
					@lock="lock"
					@hover-job="(j) => (state.hoverJob = j)"
				/>
			</aside>

			<div
				v-show="!narrow || tab === 'map' || fullMap"
				class="relative isolate min-w-0 flex-1 bg-surface-gray-1"
			>
				<RouteMap
					ref="mapRef"
					:routes="state.routes"
					:unplanned="store.unplannedJobs.value"
					:colors="colors"
					:technicians="state.technicians"
					:depot="state.plan?.depot_point"
					:focus-tech="state.focusTech"
					:open-job="state.openJob"
					:hover-job="state.hoverJob"
					:positions="positions"
					:road-source="state.plan?.road_source"
					:attribution="state.attribution"
					:best-position="store.bestPosition"
					@open-job="(j) => (state.openJob = j)"
					@hover-job="(j) => (state.hoverJob = j)"
					@drop="drop"
					@select="onSelectBox"
					@focus-tech="(t) => (state.focusTech = t)"
				/>
				<JobCard
					:job="openJobData"
					:stop="openStop"
					:tech="openTech"
					:technicians="state.technicians"
					:colors="colors"
					:readonly="readonly"
					@close="state.openJob = ''"
					@lock="(v) => lock(open, v)"
					@remove="drop({ job: open, tech: null })"
					@move="(t) => drop({ job: open, tech: t, position: -1 })"
				/>

				<div
					v-if="empty"
					class="glass absolute left-1/2 top-1/2 z-10 w-[22rem] max-w-[calc(100%-2rem)] -translate-x-1/2 -translate-y-1/2 rounded-6 p-5 text-center"
				>
					<div class="mx-auto w-fit rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
						<span class="lucide-inbox size-6" aria-hidden="true" />
					</div>
					<p class="mt-3 text-base-medium text-ink-gray-8">No jobs for this day</p>
					<p class="mt-1 text-p-sm text-ink-gray-5">
						Jobs also come from each item line of a submitted Sales Order.
					</p>
					<Button
						variant="solid"
						theme="gray"
						icon-left="lucide-plus"
						label="Add a job"
						class="mt-4"
						@click="openNewJob"
					/>
				</div>

				<div
					v-if="hasRoutes && !(narrow && open)"
					class="glass absolute left-3 top-3 z-10 flex items-center gap-2 rounded-full py-1 pl-1.5 pr-3"
				>
					<Switch v-model="scrubOn" aria-label="Show where everyone is at a time" />
					<span class="text-sm tabular-nums text-ink-gray-7">{{
						scrubOn ? fmtTime(state.scrubSec) : "Where is everyone?"
					}}</span>
					<input
						v-if="scrubOn"
						v-model.number="state.scrubSec"
						type="range"
						min="21600"
						max="75600"
						step="300"
						class="w-32 accent-current text-ink-gray-7"
						aria-label="Time of day"
					/>
				</div>

				<div class="glass absolute right-3 top-3 z-10 flex gap-0.5 rounded-4 p-0.5">
					<Tooltip v-if="!fullMap" text="Fit all routes">
						<Button
							variant="ghost"
							icon="lucide-scan"
							aria-label="Fit all routes"
							@click="mapRef?.fit()"
						/>
					</Tooltip>
					<Tooltip :text="fullMap ? 'Exit full map (F)' : 'Full map (F)'">
						<Button
							variant="ghost"
							:icon="fullMap ? 'lucide-minimize-2' : 'lucide-maximize-2'"
							:aria-label="fullMap ? 'Exit full map' : 'Full map'"
							@click="fullMap = !fullMap"
						/>
					</Tooltip>
				</div>

				<div
					v-if="!socketState.connected"
					class="glass absolute bottom-3 left-3 z-10 flex items-center gap-1.5 rounded-full px-3 py-1 text-xs text-ink-gray-7"
					role="status"
				>
					<span
						class="size-1.5 rounded-full bg-surface-amber-7"
						aria-hidden="true"
					/>Live updates paused
				</div>

				<Transition name="fade">
					<div
						v-if="snack"
						class="glass-dark absolute bottom-14 left-1/2 z-20 flex max-w-[calc(100%-1.5rem)] -translate-x-1/2 items-center gap-3 rounded-full py-1.5 pl-4 pr-1.5 text-sm"
						role="status"
					>
						<span class="min-w-0 truncate">{{ snack.text }}</span>
						<button
							class="shrink-0 rounded-full px-2.5 py-1 font-medium hover:bg-white/15"
							@click="
								undo();
								snack = null;
							"
						>
							Undo
						</button>
					</div>
				</Transition>
			</div>

			<aside
				v-if="!fullMap && (narrow ? tab === 'np' : true)"
				class="shrink-0 overflow-hidden border-outline-gray-1"
				:class="narrow ? 'w-full' : 'w-[19rem] border-l xl:w-[21rem]'"
			>
				<NotPlannedPanel
					:items="notPlanned"
					:jobs="jobIndex"
					:colors="colors"
					:readonly="readonly"
					:open-job="state.openJob"
					@open-job="(j) => (state.openJob = j)"
					@put="put"
					@drop="drop"
					@fix="fixAddress"
				/>
			</aside>
		</div>

		<section
			v-if="!fullMap && hasRoutes && (narrow ? tab === 'timeline' : showTimeline)"
			class="flex shrink-0 flex-col border-t border-outline-gray-1"
			:class="
				narrow
					? 'min-h-0 flex-1'
					: tallTimeline
					? 'h-[58vh]'
					: 'h-[clamp(220px,32vh,320px)]'
			"
			aria-label="Timeline"
		>
			<header
				v-if="!narrow"
				class="flex h-10 shrink-0 items-center gap-4 px-4 text-xs text-ink-gray-5"
			>
				<span class="text-base-medium text-ink-gray-8">Timeline</span>
				<span class="flex items-center gap-1.5"
					><i class="inline-block h-2 w-3.5 rounded-sm bg-surface-gray-3" />Working
					hours</span
				>
				<span class="flex items-center gap-1.5"
					><i class="inline-block h-2 w-3.5 rounded-sm bg-surface-red-3" />Overtime</span
				>
				<span v-if="state.traffic.length" class="flex items-center gap-1.5"
					><i class="inline-block h-2 w-3.5 rounded-sm bg-surface-amber-2" />Rush
					hour</span
				>
				<Tooltip :text="tallTimeline ? 'Smaller' : 'Taller'">
					<Button
						variant="ghost"
						size="sm"
						class="ml-auto"
						:icon="tallTimeline ? 'lucide-chevron-down' : 'lucide-chevron-up'"
						:aria-label="
							tallTimeline ? 'Make the timeline smaller' : 'Make the timeline taller'
						"
						@click="tallTimeline = !tallTimeline"
					/>
				</Tooltip>
			</header>
			<div class="min-h-0 flex-1">
				<Timeline
					:date="state.date"
					:plan="state.plan?.name"
					:routes="state.routes"
					:technicians="state.technicians"
					:colors="colors"
					:jobs="jobIndex"
					:open-job="state.openJob"
					:scrub-sec="state.scrubSec"
					:traffic="state.traffic"
					@open-job="(j) => (state.openJob = j)"
					@move="drop"
					@scrub="(s) => (state.scrubSec = s)"
					@focus="(t) => (state.focusTech = state.focusTech === t ? '' : t)"
				/>
			</div>
		</section>

		<ComparePlans
			:compare="store.compare"
			:busy="state.busy"
			@use="(i) => store.useAlternative(i).then(afterEdit)"
			@again="store.startCompare"
			@close="store.compare.open = false"
		/>
		<Dialog v-model:open="showKeys" title="Keyboard shortcuts" size="sm">
			<dl class="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2.5 text-base">
				<template v-for="[k, d] in SHORTCUTS" :key="k">
					<dt>
						<kbd
							class="rounded-1 bg-surface-gray-2 px-1.5 py-0.5 font-mono text-xs text-ink-gray-7"
							>{{ k }}</kbd
						>
					</dt>
					<dd class="text-ink-gray-7">{{ d }}</dd>
				</template>
			</dl>
		</Dialog>
		<Dialog
			:open="!!forceOffer"
			title="This breaks a rule"
			size="sm"
			message="The move is not allowed as planned. As a manager you can override it. The override is logged on the plan."
			:actions="[
				{ label: 'Do it anyway', variant: 'solid', theme: 'red', onClick: force },
				{ label: 'Cancel', onClick: ({ close }) => close() },
			]"
			@update:open="(v) => !v && (forceOffer = null)"
		/>
	</div>
</template>

<style>
.fade-enter-active,
.fade-leave-active {
	transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
	opacity: 0;
}
</style>
