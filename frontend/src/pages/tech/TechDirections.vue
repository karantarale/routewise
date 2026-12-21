<script setup>
import { computed, onMounted } from "vue";
import { fmtDist, fmtDuration } from "@/lib/time";
import { navLinks } from "@/lib/navigate";
import { useTechRoute } from "@/stores/techRoute";
import { Button } from "frappe-ui";
import TechShell from "./TechShell.vue";

const props = defineProps({ seq: String });
const tr = useTechRoute();
const stop = computed(() => tr.stops.value.find((s) => String(s.seq) === props.seq));
const steps = computed(() => stop.value?.steps || []);
// Opened straight from a link or a reload: the route is not loaded yet
onMounted(tr.ensure);
</script>

<template>
	<TechShell
		title="Directions"
		:subtitle="stop ? `To ${stop.job?.customer_name || stop.job_id}` : ''"
		:back="`/tech/stop/${seq}`"
	>
		<div
			v-if="!stop && (tr.state.loading || !tr.state.loaded)"
			class="space-y-2 p-4"
			aria-busy="true"
		>
			<div v-for="i in 5" :key="i" class="h-10 animate-pulse rounded-4 bg-surface-gray-2" />
		</div>
		<div v-else-if="!stop" class="flex flex-col items-center gap-3 px-6 py-20 text-center">
			<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
				<span class="lucide-map-pin-off size-6" aria-hidden="true" />
			</div>
			<p class="text-base-medium text-ink-gray-8">This stop is no longer on your route</p>
		</div>
		<div v-else class="px-4 pb-10 pt-4">
			<p class="text-base tabular-nums text-ink-gray-7">
				{{ fmtDuration(stop.drive_min) }} · {{ fmtDist(stop.km) }}
			</p>
			<ol v-if="steps.length" class="mt-2 divide-y divide-outline-gray-1">
				<li
					v-for="(s, i) in steps"
					:key="i"
					class="flex min-h-11 items-center gap-3 py-2 text-base"
				>
					<span class="w-6 shrink-0 text-sm tabular-nums text-ink-gray-5">{{
						i + 1
					}}</span
					><span class="flex-1 text-ink-gray-8">{{ s.text }}</span
					><span class="text-sm tabular-nums text-ink-gray-5">{{
						fmtDist(s.metres / 1000)
					}}</span>
				</li>
			</ol>
			<div v-else class="mt-4 rounded-5 bg-surface-gray-2 p-4">
				<p class="text-p-base text-ink-gray-7">
					Turn-by-turn steps are not available for this leg. Use a navigation app for
					voice directions.
				</p>
				<div class="mt-3 grid grid-cols-3 gap-2">
					<Button
						v-for="l in navLinks(stop.lat, stop.lng)"
						:key="l.label"
						size="lg"
						:label="l.label"
						:href="l.href"
					/>
				</div>
			</div>
		</div>
	</TechShell>
</template>
