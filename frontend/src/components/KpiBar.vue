<script setup>
import { Badge, Progress, Tooltip } from "frappe-ui";
import { computed } from "vue";
import { fmtDist, fmtDuration } from "@/lib/time";

const props = defineProps({
	plan: Object,
	progress: Object,
	busy: Boolean,
	traffic: { type: Array, default: () => [] },
});
const PHASES = {
	collect: "Reading jobs",
	roads: "Getting road times",
	solve: "Finding the best routes",
	save: "Saving the plan",
	draw: "Drawing roads",
};
const roadTimes = computed(() => ["Roads", "Times only"].includes(props.plan?.road_source));
const status = computed(() => {
	const s = props.plan?.status;
	if (s === "Published") return { label: "Published", theme: "green" };
	if (s === "Failed") return { label: "Failed", theme: "red" };
	if (props.plan?.jobs_planned) return { label: "Draft", theme: "gray" };
	return null;
});
</script>

<template>
	<div class="shrink-0 border-b border-outline-gray-1">
		<div
			v-if="busy"
			class="flex items-center gap-4 px-3 py-3 sm:px-5"
			role="status"
			aria-live="polite"
		>
			<span class="shrink-0 text-base text-ink-gray-7"
				>{{ PHASES[progress?.phase] || "Starting" }}…</span
			>
			<Progress :value="progress?.pct || 3" size="md" class="flex-1" />
			<span v-if="progress?.elapsed" class="shrink-0 text-sm tabular-nums text-ink-gray-5"
				>{{ progress.elapsed }} s</span
			>
		</div>
		<div v-else-if="plan" class="flex items-center overflow-x-auto">
			<dl class="flex shrink-0 divide-x divide-outline-gray-2">
				<div class="px-3 py-2 sm:px-5">
					<dt class="text-xs text-ink-gray-5">Planned</dt>
					<dd class="mt-0.5 text-lg-semibold tabular-nums text-ink-gray-9">
						{{ plan.jobs_planned
						}}<span class="text-ink-gray-5">/{{ plan.jobs_total }}</span>
					</dd>
				</div>
				<div class="px-3 py-2 sm:px-5">
					<dt class="text-xs text-ink-gray-5">Driving</dt>
					<dd
						class="mt-0.5 whitespace-nowrap text-lg-semibold tabular-nums text-ink-gray-9"
					>
						{{ fmtDuration(plan.drive_min) }}
					</dd>
				</div>
				<div class="px-3 py-2 sm:px-5">
					<dt class="text-xs text-ink-gray-5">Distance</dt>
					<dd
						class="mt-0.5 whitespace-nowrap text-lg-semibold tabular-nums text-ink-gray-9"
					>
						{{ fmtDist(plan.drive_km) }}
					</dd>
				</div>
				<div class="px-3 py-2 sm:px-5">
					<dt class="text-xs text-ink-gray-5">Overtime</dt>
					<dd
						class="mt-0.5 whitespace-nowrap text-lg-semibold tabular-nums"
						:class="plan.overtime_min ? 'text-ink-red-5' : 'text-ink-gray-9'"
					>
						{{ fmtDuration(plan.overtime_min) }}
					</dd>
				</div>
				<div class="px-3 py-2 sm:px-5">
					<dt class="text-xs text-ink-gray-5">Day filled</dt>
					<dd class="mt-0.5 text-lg-semibold tabular-nums text-ink-gray-9">
						{{ Math.round(plan.utilization_pct || 0) }}%
					</dd>
				</div>
			</dl>
			<div class="ml-auto flex shrink-0 items-center gap-2 px-3 sm:px-5">
				<Badge
					v-if="status"
					:label="status.label"
					:theme="status.theme"
					variant="subtle"
					:title="plan.status === 'Failed' ? plan.last_error : undefined"
				/>
				<Tooltip
					v-if="traffic.length"
					text="Drives are slower at the rush hours set in Settings, Traffic"
				>
					<Badge
						label="Rush-hour traffic"
						theme="amber"
						variant="subtle"
						class="max-lg:hidden"
					/>
				</Tooltip>
				<span
					v-if="plan.road_source"
					class="flex items-center gap-1.5 whitespace-nowrap text-sm text-ink-gray-5 max-lg:hidden"
				>
					<span
						class="size-1.5 rounded-full"
						:class="roadTimes ? 'bg-surface-green-7' : 'bg-surface-amber-7'"
						aria-hidden="true"
					/>
					{{ roadTimes ? "Road times" : "Estimated times" }}
				</span>
			</div>
		</div>
	</div>
</template>
