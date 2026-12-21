<script setup>
import { Breadcrumbs, Button, Dialog, Dropdown, PageHeader, TextInput, Tooltip } from "frappe-ui";
import { computed, nextTick, ref } from "vue";
import { fmtDay } from "@/lib/time";

const props = defineProps({
	date: String,
	depot: String,
	depots: Array,
	plan: Object,
	busy: Boolean,
	hasRoutes: Boolean,
	query: String,
	narrow: Boolean,
	showDays: Boolean,
	showTimeline: Boolean,
	plannable: Number,
	noJobs: Boolean,
});
const emit = defineEmits([
	"day",
	"depot",
	"style",
	"run",
	"cancel",
	"publish",
	"undo",
	"redo",
	"unlock",
	"search",
	"update:query",
	"shortcuts",
	"toggle-days",
	"toggle-timeline",
	"plan-days",
	"redraw",
	"compare",
	"plan-week",
]);

const STYLES = [
	{ label: "Balanced", icon: "lucide-scale" },
	{ label: "Least driving", icon: "lucide-car" },
	{ label: "Important jobs first", icon: "lucide-flag" },
	{ label: "Fair workload", icon: "lucide-users" },
];
const style = computed(() => props.plan?.planning_style || "Balanced");
const styleIcon = computed(
	() => STYLES.find((s) => s.label === style.value)?.icon || "lucide-sliders-horizontal"
);
const styleOptions = computed(() =>
	STYLES.map((s) => ({
		label: s.label,
		icon: s.icon,
		selected: s.label === style.value,
		onClick: () => emit("style", s.label),
	}))
);
const published = computed(() => props.plan?.status === "Published");
const dayLabel = computed(() =>
	fmtDay(props.date, { weekday: "short", day: "numeric", month: "short", year: "numeric" })
);
const depotOptions = computed(() =>
	(props.depots || []).map((d) => ({
		label: d.name,
		icon: "lucide-warehouse",
		selected: d.name === props.depot,
		onClick: () => emit("depot", d.name),
	}))
);

// On a phone the search box does not fit in the header: it opens in a small dialog.
const searchOpen = ref(false);
const searchInput = ref(null);
async function openSearch() {
	searchOpen.value = true;
	await nextTick();
	searchInput.value?.$el?.querySelector?.("input")?.focus();
}
function runSearch() {
	emit("search");
	searchOpen.value = false;
}

const more = computed(() => {
	const plan = [
		...(props.hasRoutes
			? [
					{
						label: "Fill gaps, keep the rest",
						icon: "lucide-puzzle",
						disabled: props.busy,
						onClick: () => emit("run", "fill"),
					},
					{
						label: "Compare plans",
						icon: "lucide-columns-3",
						disabled: props.busy,
						onClick: () => emit("compare"),
					},
			  ]
			: []),
		{
			label: props.plannable
				? `Plan the ${props.plannable} other days with jobs`
				: "Plan other days with jobs",
			icon: "lucide-calendar-check",
			disabled: props.busy || !props.plannable,
			onClick: () => emit("plan-days"),
		},
		{
			label: "Plan the next 3 days together",
			icon: "lucide-calendar-range",
			disabled: props.busy,
			onClick: () => emit("plan-week", 3),
		},
		{
			label: "Plan the next 7 days together",
			icon: "lucide-calendar-days",
			disabled: props.busy,
			onClick: () => emit("plan-week", 7),
		},
	];
	const board = [
		...(props.narrow
			? [
					{ label: "Search jobs", icon: "lucide-search", onClick: openSearch },
					{
						label: `Style: ${style.value}`,
						icon: styleIcon.value,
						submenu: styleOptions.value,
					},
			  ]
			: []),
		...(props.hasRoutes
			? [
					{
						label: "Unlock all jobs",
						icon: "lucide-lock-open",
						disabled: props.busy,
						onClick: () => emit("unlock"),
					},
			  ]
			: []),
		...(props.plan?.road_source === "Partly estimated"
			? [
					{
						label: "Redraw roads",
						description: "Some travel times were estimated",
						icon: "lucide-route",
						disabled: props.busy,
						onClick: () => emit("redraw"),
					},
			  ]
			: []),
		{
			label: "Day strip",
			icon: "lucide-calendar",
			switch: true,
			switchValue: props.showDays,
			onClick: () => emit("toggle-days"),
		},
		{
			label: "Timeline",
			icon: "lucide-gantt-chart",
			switch: true,
			switchValue: props.showTimeline,
			onClick: () => emit("toggle-timeline"),
		},
		{
			label: "Keyboard shortcuts",
			icon: "lucide-keyboard",
			onClick: () => emit("shortcuts"),
		},
	];
	return [
		{ group: "Plan", options: plan },
		{ group: "Board", options: board },
	];
});
</script>

<template>
	<PageHeader class="gap-2">
		<Breadcrumbs :items="[{ label: 'Dispatch' }]" class="max-xl:hidden" />
		<div class="flex min-w-0 items-center gap-1 xl:ml-3">
			<Tooltip text="Previous day (←)">
				<Button
					variant="ghost"
					icon="lucide-chevron-left"
					aria-label="Previous day"
					@click="emit('day', -1)"
				/>
			</Tooltip>
			<span
				class="min-w-[8.5rem] whitespace-nowrap text-center text-base-medium tabular-nums text-ink-gray-8 max-sm:min-w-0"
				>{{ dayLabel }}</span
			>
			<Tooltip text="Next day (→)">
				<Button
					variant="ghost"
					icon="lucide-chevron-right"
					aria-label="Next day"
					@click="emit('day', 1)"
				/>
			</Tooltip>
			<Dropdown v-if="depots.length > 1" :options="depotOptions">
				<Button
					variant="subtle"
					icon-left="lucide-warehouse"
					:label="depot"
					icon-right="lucide-chevron-down"
					class="ml-1 max-lg:hidden"
					aria-label="Depot"
				/>
			</Dropdown>
		</div>

		<div v-if="!narrow" class="w-60 min-w-0 shrink">
			<TextInput
				id="rw-search"
				:model-value="query"
				type="search"
				placeholder="Search jobs or customers"
				aria-label="Search jobs or customers"
				@update:model-value="(v) => emit('update:query', v)"
				@keydown.enter="emit('search')"
			>
				<template #prefix
					><span class="lucide-search size-4 text-ink-gray-5" aria-hidden="true"
				/></template>
			</TextInput>
		</div>

		<div class="ml-auto flex shrink-0 items-center gap-1">
			<template v-if="hasRoutes">
				<Tooltip text="Undo (Ctrl Z)">
					<Button
						variant="ghost"
						icon="lucide-undo-2"
						aria-label="Undo"
						:disabled="busy"
						class="max-md:hidden"
						@click="emit('undo')"
					/>
				</Tooltip>
				<Tooltip text="Redo (Ctrl Shift Z)">
					<Button
						variant="ghost"
						icon="lucide-redo-2"
						aria-label="Redo"
						:disabled="busy"
						class="max-md:hidden"
						@click="emit('redo')"
					/>
				</Tooltip>
			</template>
			<Dropdown :options="more" align="end">
				<Button variant="ghost" icon="lucide-ellipsis" aria-label="More actions" />
			</Dropdown>

			<Dropdown v-if="!narrow && !busy" :options="styleOptions" align="end">
				<Button
					variant="subtle"
					:icon-left="styleIcon"
					:label="style"
					icon-right="lucide-chevron-down"
					aria-label="Planning style"
				/>
			</Dropdown>
			<Button v-if="busy" label="Cancel" @click="emit('cancel')" />
			<Tooltip
				v-else-if="!hasRoutes"
				:text="noJobs ? 'Add a job for this day first' : 'Plan the day (P)'"
			>
				<Button
					variant="solid"
					theme="gray"
					icon-left="lucide-sparkles"
					label="Plan day"
					:disabled="noJobs"
					@click="emit('run', 'full')"
				/>
			</Tooltip>
			<template v-else>
				<Tooltip text="Re-plan, keep locked jobs (R)">
					<Button
						variant="subtle"
						icon-left="lucide-refresh-cw"
						label="Re-plan"
						class="max-sm:hidden"
						@click="emit('run', 'replan')"
					/>
				</Tooltip>
				<Button
					variant="solid"
					theme="gray"
					icon-left="lucide-send"
					:label="published ? 'Re-publish' : 'Publish'"
					@click="emit('publish')"
				/>
			</template>
		</div>
	</PageHeader>

	<Dialog v-model:open="searchOpen" title="Search jobs" size="sm">
		<TextInput
			ref="searchInput"
			:model-value="query"
			type="search"
			placeholder="Job or customer"
			aria-label="Search jobs or customers"
			@update:model-value="(v) => emit('update:query', v)"
			@keydown.enter="runSearch"
		/>
		<div class="mt-4 flex justify-end">
			<Button variant="solid" theme="gray" label="Find" @click="runSearch" />
		</div>
	</Dialog>
</template>
