<script setup>
import { Badge, Button, Tooltip } from "frappe-ui";
import { computed } from "vue";
import { REASONS, REASON_ICON } from "@/lib/colors";
import DragList from "./DragList.vue";

const props = defineProps({
	items: Array,
	jobs: Object,
	colors: Object,
	readonly: Boolean,
	openJob: String,
});
const emit = defineEmits(["open-job", "put", "drop", "fix"]);

const groups = computed(() => {
	const g = {};
	for (const n of props.items || []) (g[n.reason || "DOES_NOT_FIT"] ||= []).push(n);
	return Object.entries(g).sort((a, b) => b[1].length - a[1].length);
});
const job = (n) => props.jobs[n.job] || {};
const meta = (n) =>
	[job(n).job_type, job(n).duration_min ? `${job(n).duration_min} min` : "", n.job]
		.filter(Boolean)
		.join(" · ");
</script>

<template>
	<div class="flex h-full flex-col">
		<div class="flex h-11 shrink-0 items-center gap-2 px-4">
			<h2 class="text-base-semibold text-ink-gray-8">Not planned</h2>
			<Badge :label="String(items.length)" variant="subtle" />
		</div>

		<div v-if="!items.length" class="flex flex-col items-center gap-3 px-4 py-12 text-center">
			<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
				<span class="lucide-circle-check size-6" aria-hidden="true" />
			</div>
			<p class="text-base-medium text-ink-gray-8">Every job has a place</p>
		</div>

		<div class="min-h-0 flex-1 space-y-4 overflow-y-auto px-2 pb-10">
			<section v-for="[reason, rows] in groups" :key="reason">
				<h3 class="flex h-7 items-center gap-2 px-2 text-sm text-ink-gray-5">
					<span
						class="size-3.5 shrink-0"
						:class="REASON_ICON[reason] || 'lucide-circle-help'"
						aria-hidden="true"
					/>
					<span class="truncate">{{ REASONS[reason] || reason }}</span>
					<span class="tabular-nums">{{ rows.length }}</span>
				</h3>
				<DragList
					:pull="'clone'"
					:put="false"
					:sort="false"
					:disabled="readonly"
					class="space-y-px"
					@drop="emit('drop', $event)"
				>
					<article
						v-for="n in rows"
						:key="n.job"
						:data-job="n.job"
						data-handle
						class="group flex cursor-pointer items-start gap-2 rounded-4 px-2 py-2"
						:class="
							openJob === n.job ? 'bg-surface-gray-3' : 'hover:bg-surface-gray-2'
						"
						:title="readonly ? '' : 'Drag onto a technician'"
						@click="emit('open-job', n.job)"
					>
						<div class="min-w-0 flex-1">
							<div class="flex items-center gap-1.5">
								<span
									v-if="['Urgent', 'High'].includes(job(n).priority)"
									class="size-3.5 shrink-0"
									:class="
										job(n).priority === 'Urgent'
											? 'lucide-circle-alert text-ink-red-5'
											: 'lucide-chevrons-up text-ink-amber-6'
									"
									:aria-label="job(n).priority"
								/>
								<span class="truncate text-base text-ink-gray-8">{{
									job(n).customer_name || n.job
								}}</span>
							</div>
							<div class="mt-0.5 truncate text-sm text-ink-gray-5">
								{{ meta(n) }}
							</div>
							<p v-if="n.detail" class="mt-1 text-p-sm text-ink-gray-6">
								{{ n.detail }}
							</p>
							<div
								v-if="(n.hint_technician && !readonly) || n.reason === 'NO_PIN'"
								class="mt-1.5 flex flex-wrap gap-1.5"
							>
								<Tooltip
									v-if="n.hint_technician && !readonly"
									:text="`Adds ${n.hint_extra_min} min to the route`"
								>
									<Button
										size="sm"
										variant="subtle"
										:label="`Put with ${n.hint_technician}`"
										@click.stop="emit('put', n)"
									>
										<template #prefix>
											<span
												class="size-2 rounded-full"
												:style="{ background: colors[n.hint_technician] }"
												aria-hidden="true"
											/>
										</template>
									</Button>
								</Tooltip>
								<Button
									v-if="n.reason === 'NO_PIN'"
									size="sm"
									variant="subtle"
									icon-left="lucide-map-pin"
									label="Fix address"
									@click.stop="emit('fix', n)"
								/>
							</div>
						</div>
					</article>
				</DragList>
			</section>
		</div>
	</div>
</template>
