<script setup>
import { computed, ref, watch } from "vue";
import { addDays, fmtDay, isoDay } from "@/lib/time";
import { Button } from "frappe-ui";

const props = defineProps({
	days: Array,
	current: String,
	start: String,
	cols: { type: Number, default: 14 },
});
const emit = defineEmits(["pick", "shift"]);

const today = ref(isoDay(new Date()));
const byDate = computed(() => Object.fromEntries((props.days || []).map((d) => [d.date, d])));
const cells = computed(() =>
	Array.from({ length: props.cols }, (_, i) => {
		const date = addDays(props.start, i);
		return byDate.value[date] || { date, jobs: 0, loading: true };
	})
);
const end = computed(() => addDays(props.start, props.cols - 1));
const sameMonth = computed(
	() => fmtDay(props.start, { month: "short" }) === fmtDay(end.value, { month: "short" })
);
const range = computed(() =>
	sameMonth.value
		? `${fmtDay(props.start, { month: "short", day: "numeric" })} – ${fmtDay(end.value, {
				day: "numeric",
		  })}`
		: `${fmtDay(props.start, { day: "numeric", month: "short" })} – ${fmtDay(end.value, {
				day: "numeric",
				month: "short",
		  })}`
);
const year = computed(() => fmtDay(props.start, { month: "long", year: "numeric" }));

// Keep the chosen day inside the visible weeks
watch(
	() => [props.current, props.cols],
	() => {
		if (props.current < props.start || props.current > end.value)
			emit("shift", weekStart(props.current));
	}
);
function weekStart(iso) {
	const d = new Date(`${iso}T12:00:00`);
	return addDays(iso, -((d.getDay() + 6) % 7));
}

// The day can already be today while the strip shows other weeks, so move the strip too.
// Read the clock again: the page can stay open past midnight.
function goToday() {
	today.value = isoDay(new Date());
	if (today.value < props.start || today.value > end.value)
		emit("shift", weekStart(today.value));
	if (today.value !== props.current) emit("pick", today.value);
}

const load = (d) =>
	d.holiday ? 0 : d.capacity_hours ? d.job_hours / d.capacity_hours : d.jobs ? 2 : 0;
const tone = (p) =>
	p >= 1 ? "bg-surface-red-7" : p >= 0.85 ? "bg-surface-amber-7" : "bg-surface-gray-7";
const STATUS = {
	Published: ["bg-surface-green-7", "Published"],
	Planned: ["bg-surface-blue-7", "Planned, not published"],
	Planning: ["bg-surface-amber-7", "Planning now"],
	Failed: ["bg-surface-red-7", "Planning failed"],
	Draft: ["bg-surface-gray-5", "Not planned yet"],
};
const weekend = (iso) => [0, 6].includes(new Date(`${iso}T12:00:00`).getDay());
const label = (d) =>
	`${fmtDay(d.date, { weekday: "long", day: "numeric", month: "long" })}: ${
		d.holiday ? "day off" : `${d.jobs || 0} jobs`
	}${d.plan ? `, ${STATUS[d.plan.status]?.[1] || d.plan.status}` : ""}`;
</script>

<template>
	<div
		class="flex shrink-0 flex-col gap-1 border-b border-outline-gray-1 px-3 py-2 sm:px-5 lg:flex-row lg:items-stretch lg:gap-3"
	>
		<div
			class="flex shrink-0 items-center justify-between lg:w-[9rem] lg:flex-col lg:items-start lg:justify-center lg:gap-1"
		>
			<div>
				<div class="text-base-medium text-ink-gray-8">{{ range }}</div>
				<div class="text-xs text-ink-gray-5">{{ year }}</div>
			</div>
			<div class="-ml-1.5 flex items-center">
				<Button
					variant="ghost"
					size="sm"
					icon="lucide-chevron-left"
					aria-label="Previous weeks"
					@click="emit('shift', addDays(start, -7))"
				/>
				<Button variant="ghost" size="sm" label="Today" @click="goToday" />
				<Button
					variant="ghost"
					size="sm"
					icon="lucide-chevron-right"
					aria-label="Next weeks"
					@click="emit('shift', addDays(start, 7))"
				/>
			</div>
		</div>

		<div
			class="grid min-w-0 flex-1 gap-1"
			:style="{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }"
			role="listbox"
			aria-label="Days"
		>
			<button
				v-for="d in cells"
				:key="d.date"
				role="option"
				:aria-selected="d.date === current"
				:aria-label="label(d)"
				class="flex min-w-0 flex-col items-center gap-1 rounded-4 px-1 py-1.5 transition-colors"
				:class="[
					d.date === current ? 'bg-surface-gray-3' : 'hover:bg-surface-gray-2',
					d.holiday || (weekend(d.date) && !d.jobs)
						? 'text-ink-gray-4'
						: 'text-ink-gray-8',
				]"
				@click="emit('pick', d.date)"
			>
				<span class="text-2xs font-medium uppercase tracking-wide text-ink-gray-5">{{
					fmtDay(d.date, { weekday: "short" })
				}}</span>
				<span
					class="grid size-6 place-items-center rounded-full text-sm font-semibold tabular-nums"
					:class="d.date === today ? 'bg-surface-red-7 text-white' : ''"
					>{{ fmtDay(d.date, { day: "numeric" }) }}</span
				>
				<span
					class="block h-1 w-full max-w-[3.5rem] overflow-hidden rounded-full"
					:class="d.holiday || !d.jobs ? 'bg-surface-gray-2' : 'bg-surface-gray-3'"
				>
					<span
						v-if="d.jobs && !d.holiday"
						class="block h-full rounded-full"
						:class="tone(load(d))"
						:style="{ width: Math.min(100, load(d) * 100) + '%' }"
					/>
				</span>
				<span class="flex h-4 items-center gap-1 text-2xs tabular-nums text-ink-gray-5">
					<span
						v-if="d.plan"
						class="size-1.5 shrink-0 rounded-full"
						:class="STATUS[d.plan.status]?.[0] || 'bg-surface-gray-5'"
						:title="STATUS[d.plan.status]?.[1]"
					/>
					<template v-if="d.holiday">Off</template>
					<template v-else-if="d.jobs"
						>{{ d.jobs }}<span class="max-sm:hidden">&nbsp;jobs</span></template
					>
					<template v-else>–</template>
				</span>
			</button>
		</div>

		<div
			class="hidden shrink-0 flex-col justify-center gap-1 text-2xs text-ink-gray-5 2xl:flex"
		>
			<span class="flex items-center gap-1.5"
				><i class="size-1.5 rounded-full bg-surface-green-7" />Published</span
			>
			<span class="flex items-center gap-1.5"
				><i class="size-1.5 rounded-full bg-surface-blue-7" />Planned</span
			>
			<span class="flex items-center gap-1.5"
				><i class="size-1.5 rounded-full bg-surface-gray-5" />Not planned</span
			>
		</div>
	</div>
</template>
