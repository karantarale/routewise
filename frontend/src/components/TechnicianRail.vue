<script setup>
import { computed } from "vue";
import { textOn } from "@/lib/colors";
import { fmtDist, fmtDuration, fmtTime, toSec } from "@/lib/time";
import DragList from "./DragList.vue";
import { Avatar, Badge, Button, Tooltip } from "frappe-ui";

const props = defineProps({
	technicians: Array,
	routes: Array,
	colors: Object,
	jobs: Object,
	focusTech: String,
	openJob: String,
	hoverJob: String,
	readonly: Boolean,
});
const emit = defineEmits(["focus", "open-job", "drop", "lock", "hover-job"]);

const byTech = computed(() =>
	Object.fromEntries((props.routes || []).map((r) => [r.technician, r]))
);
const sorted = computed(() =>
	[...(props.technicians || [])].sort((a, b) => a.name.localeCompare(b.name))
);

// What the technician reported from the app
const LIVE = { "On the way": "On the way", Arrived: "On site" };
const finished = (s) => ["Done", "Could not do"].includes(s.done_status);

const jobStops = (tech) => (byTech.value[tech]?.stops || []).filter((s) => s.type === "Job");
function load(tech) {
	const r = byTech.value[tech];
	if (!r) return 0;
	const shift = toSec(r.shift_end) - toSec(r.start_time);
	return shift > 0 ? Math.min(1.2, (toSec(r.end_time) - toSec(r.start_time)) / shift) : 0;
}
// The load bar is in the route's colour, since the colour names the technician. Overtime is red.
const within = (p) => `${p > 1 ? 100 / p : p * 100}%`;
const over = (p) => `${p > 1 ? ((p - 1) / p) * 100 : 0}%`;
const name = (t) => t.technician_name || t.name;
const count = (tech) => {
	const n = jobStops(tech).length;
	return `${n} ${n === 1 ? "job" : "jobs"}`;
};
</script>

<template>
	<div class="h-full space-y-1 overflow-y-auto p-2 pb-10">
		<section
			v-for="t in sorted"
			:key="t.name"
			class="rounded-5 p-1 transition-[background-color,opacity]"
			:class="[
				focusTech === t.name ? 'bg-surface-gray-2' : '',
				focusTech && focusTech !== t.name ? 'opacity-60' : '',
			]"
		>
			<button
				class="flex w-full items-center gap-3 rounded-4 px-2 py-2 text-left transition-colors hover:bg-surface-gray-2"
				:aria-pressed="focusTech === t.name"
				@click="emit('focus', focusTech === t.name ? '' : t.name)"
			>
				<span
					class="shrink-0 rounded-full p-[2px]"
					:style="{ boxShadow: `0 0 0 2px ${colors[t.name]}` }"
				>
					<Avatar :label="name(t)" :image="t.image" size="md" />
				</span>
				<span class="min-w-0 flex-1">
					<span class="flex items-center gap-2">
						<span class="truncate text-base-medium text-ink-gray-9">{{
							name(t)
						}}</span>
						<Badge
							v-if="byTech[t.name]?.overtime_min"
							theme="red"
							variant="subtle"
							size="sm"
							:label="`+${fmtDuration(byTech[t.name].overtime_min)}`"
							class="ml-auto shrink-0"
						/>
						<span
							v-else
							class="ml-auto shrink-0 text-xs tabular-nums text-ink-gray-5"
							>{{
								byTech[t.name]
									? `${Math.round(load(t.name) * 100)}%`
									: count(t.name)
							}}</span
						>
					</span>
					<template v-if="byTech[t.name]">
						<span class="mt-0.5 block truncate text-xs tabular-nums text-ink-gray-5"
							>{{ fmtTime(byTech[t.name].start_time) }}–{{
								fmtTime(byTech[t.name].end_time)
							}}
							· {{ fmtDuration(byTech[t.name].drive_min) }} ·
							{{ fmtDist(byTech[t.name].drive_km) }}</span
						>
						<span
							class="mt-2 flex h-1 overflow-hidden rounded-full bg-surface-gray-3"
							role="progressbar"
							:aria-valuenow="Math.round(load(t.name) * 100)"
							aria-valuemin="0"
							aria-valuemax="100"
							:aria-label="`Day filled ${Math.round(load(t.name) * 100)}%`"
						>
							<span
								class="h-full"
								:style="{
									width: within(load(t.name)),
									background: colors[t.name],
								}"
							/>
							<span
								v-if="load(t.name) > 1"
								class="h-full bg-surface-red-7"
								:style="{ width: over(load(t.name)) }"
							/>
						</span>
					</template>
					<span
						v-else-if="t.note"
						class="mt-0.5 block truncate text-xs text-ink-amber-6"
						>{{ t.note }}</span
					>
				</span>
			</button>
			<DragList
				:tech="t.name"
				:disabled="readonly"
				class="mt-0.5 space-y-px pb-1"
				@drop="emit('drop', $event)"
			>
				<div
					v-for="(s, i) in jobStops(t.name)"
					:key="s.job"
					:data-job="s.job"
					class="group grid h-8 grid-cols-[1.25rem_minmax(0,1fr)_4.5rem_1.5rem] items-center gap-2 rounded-4 pl-[0.875rem] pr-1 text-sm transition-colors"
					:class="
						openJob === s.job || hoverJob === s.job
							? 'bg-surface-gray-3'
							: 'hover:bg-surface-gray-2'
					"
					@mouseenter="emit('hover-job', s.job)"
					@mouseleave="emit('hover-job', '')"
				>
					<span
						data-handle
						class="grid size-[1.125rem] cursor-grab place-items-center rounded-full text-2xs font-semibold"
						:class="finished(s) && 'bg-surface-gray-3 text-ink-gray-6'"
						:style="
							finished(s)
								? {}
								: {
										background: colors[t.name],
										color: textOn(colors[t.name] || '#0072B2'),
								  }
						"
						title="Drag to move"
					>
						<span
							v-if="s.done_status === 'Done'"
							class="lucide-check size-3"
							aria-hidden="true"
						/>
						<span
							v-else-if="s.done_status === 'Could not do'"
							class="lucide-x size-3"
							aria-hidden="true"
						/>
						<template v-else>{{ i + 1 }}</template>
					</span>
					<button
						class="truncate text-left"
						:class="finished(s) ? 'text-ink-gray-5' : 'text-ink-gray-8'"
						:title="jobs[s.job]?.customer_name || s.job"
						@click="emit('open-job', s.job)"
					>
						{{ jobs[s.job]?.customer_name || s.job }}
					</button>
					<span
						v-if="LIVE[s.done_status]"
						class="flex items-center justify-end gap-1 truncate text-xs text-ink-blue-link"
					>
						<span
							class="size-1.5 shrink-0 animate-pulse rounded-full bg-surface-blue-7"
							aria-hidden="true"
						/>{{ LIVE[s.done_status] }}
					</span>
					<span
						v-else
						class="text-right text-xs tabular-nums"
						:class="s.warnings ? 'text-ink-red-5' : 'text-ink-gray-5'"
						>{{ fmtTime(s.arrive) }}</span
					>
					<span class="grid place-items-center">
						<Tooltip v-if="s.warnings" text="Misses its time window">
							<span
								class="lucide-triangle-alert size-3.5 text-ink-amber-6"
								aria-hidden="true"
							/>
						</Tooltip>
						<Button
							v-else
							variant="ghost"
							size="xs"
							:icon="s.locked ? 'lucide-lock' : 'lucide-lock-open'"
							:aria-label="s.locked ? 'Unlock job' : 'Lock job'"
							:class="
								s.locked
									? 'text-ink-gray-6'
									: 'opacity-0 focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100'
							"
							@click="emit('lock', s.job, !s.locked)"
						/>
					</span>
				</div>
				<p
					v-if="!jobStops(t.name).length"
					class="mx-2 rounded-4 border border-dashed border-outline-gray-2 py-2 text-center text-xs text-ink-gray-5"
				>
					Drop a job here
				</p>
			</DragList>
		</section>
	</div>
</template>
