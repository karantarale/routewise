<script setup>
import { Button, Dialog } from "frappe-ui";
import { computed } from "vue";
import { fmtDuration } from "@/lib/time";

const props = defineProps({ compare: Object, busy: Boolean });
const emit = defineEmits(["use", "again", "close"]);

// better: +1 when a bigger number is better, -1 when a smaller one is
const ROWS = [
	{ key: "planned", label: "Jobs planned", better: 1 },
	{ key: "not_planned", label: "Not planned", better: -1 },
	{ key: "drive_min", label: "Driving", better: -1, time: true },
	{ key: "overtime_min", label: "Overtime", better: -1, time: true },
	{
		key: "spread_min",
		label: "Busiest vs. least busy",
		better: -1,
		time: true,
		noCurrent: true,
	},
];

const current = computed(() => props.compare.data?.current || {});
const cards = computed(() => props.compare.data?.candidates || []);
const show = (row, value) => (row.time ? fmtDuration(value) : value);

function delta(row, value) {
	if (row.noCurrent) return null;
	const d = value - (current.value[row.key] ?? 0);
	if (!d) return { text: "same", cls: "text-ink-gray-5" };
	const good = d * row.better > 0;
	const text = `${d > 0 ? "+" : "−"}${row.time ? fmtDuration(Math.abs(d)) : Math.abs(d)}`;
	return { text, cls: good ? "text-ink-green-5" : "text-ink-red-5" };
}
</script>

<template>
	<Dialog
		:model-value="compare.open"
		title="Compare plans"
		size="4xl"
		@update:model-value="emit('close')"
	>
		<template #default>
			<p class="mb-3 text-sm text-ink-gray-7">
				The same day, planned in each style. Changes are against the plan you have now.
				Nothing changes until you pick one.
			</p>
			<div
				v-if="compare.loading"
				class="flex flex-col items-center gap-3 py-12 text-center text-base text-ink-gray-5"
				role="status"
			>
				<span class="lucide-loader-circle size-6 animate-spin" aria-hidden="true" />
				Planning the day in every style. This takes about as long as one plan.
			</div>
			<div
				v-else-if="compare.error"
				class="flex items-center gap-2 rounded-5 bg-surface-red-2 p-4 text-base text-ink-red-6"
				role="alert"
			>
				{{ compare.error }}
				<Button class="ml-auto" label="Try again" @click="emit('again')" />
			</div>
			<div v-else-if="cards.length" class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
				<article
					v-for="c in cards"
					:key="c.index"
					class="flex flex-col rounded-5 border border-outline-gray-2 p-3"
				>
					<h3 class="text-base-semibold text-ink-gray-9">{{ c.styles.join(" · ") }}</h3>
					<dl class="mt-2 flex-1 space-y-1.5 text-sm">
						<div
							v-for="row in ROWS"
							:key="row.key"
							class="flex items-baseline justify-between gap-2"
						>
							<dt class="text-ink-gray-5">{{ row.label }}</dt>
							<dd class="text-ink-gray-9">
								{{ show(row, c.kpis[row.key]) }}
								<span
									v-if="delta(row, c.kpis[row.key])"
									class="ml-1 text-xs"
									:class="delta(row, c.kpis[row.key]).cls"
									>{{ delta(row, c.kpis[row.key]).text }}</span
								>
							</dd>
						</div>
					</dl>
					<Button
						class="mt-3 w-full"
						variant="solid"
						theme="gray"
						label="Use this plan"
						:disabled="busy"
						@click="emit('use', c.index)"
					/>
				</article>
			</div>
		</template>
	</Dialog>
</template>
