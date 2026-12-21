<script setup>
import { Breadcrumbs, Button, PageHeader } from "frappe-ui";
import { computed, defineAsyncComponent, onMounted, provide, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import PreviewMap from "@/components/PreviewMap.vue";
import { STEPS, useSetup } from "@/stores/setup";

const route = useRoute();
const router = useRouter();
const setup = useSetup();
const { state, done, status } = setup;

const parts = {
	welcome: defineAsyncComponent(() => import("./steps/Welcome.vue")),
	roads: defineAsyncComponent(() => import("./steps/MapRoads.vue")),
	traffic: defineAsyncComponent(() => import("./steps/Traffic.vue")),
	depots: defineAsyncComponent(() => import("./steps/Depots.vue")),
	hours: defineAsyncComponent(() => import("./steps/WorkingDay.vue")),
	skills: defineAsyncComponent(() => import("./steps/SkillsJobTypes.vue")),
	technicians: defineAsyncComponent(() => import("./steps/Technicians.vue")),
	extras: defineAsyncComponent(() => import("./steps/Extras.vue")),
	style: defineAsyncComponent(() => import("./steps/PlanningStyle.vue")),
	jobs: defineAsyncComponent(() => import("./steps/Jobs.vue")),
	ready: defineAsyncComponent(() => import("./steps/Ready.vue")),
};

// What the right-hand map shows. Steps update it through `preview`.
const preview = ref({ points: [], shape: "", pin: null, pickable: false, onPick: null });
provide("preview", preview);

const index = computed(() =>
	Math.max(
		0,
		STEPS.findIndex((s) => s.id === route.params.step)
	)
);
const current = computed(() => STEPS[index.value]);

onMounted(start);

async function start() {
	if (!(await setup.load())) return;
	if (!route.params.step) {
		const resume = STEPS.findIndex((s) => s.id === state.data.setup_step);
		router.replace(`/setup/${STEPS[Math.max(0, resume)].id}`);
	}
	preview.value.points = state.depots.map((d) => [d.latitude, d.longitude]).filter((p) => p[0]);
}

const go = (id) => router.push(`/setup/${id}`);
const next = () => go(STEPS[Math.min(STEPS.length - 1, index.value + 1)].id);
const back = () => go(STEPS[Math.max(0, index.value - 1)].id);
provide("nav", { next, back, go, index });
</script>

<template>
	<PageHeader>
		<Breadcrumbs
			:items="[{ label: 'Guided setup', route: '/setup' }, { label: current.label }]"
		/>
		<span class="ml-auto flex items-center gap-2 text-sm tabular-nums text-ink-gray-5">
			<span v-if="state.saving" class="flex items-center gap-1.5"
				><span
					class="lucide-loader-circle size-3.5 animate-spin"
					aria-hidden="true"
				/>Saving</span
			>
			Step {{ index + 1 }} of {{ STEPS.length }}
		</span>
	</PageHeader>

	<div class="grid h-full min-h-0 grid-cols-1 lg:grid-cols-[16rem_minmax(0,1fr)_minmax(0,36%)]">
		<nav
			class="hidden overflow-y-auto border-r border-outline-gray-1 p-2 pb-10 lg:block"
			aria-label="Setup steps"
		>
			<ol class="space-y-0.5">
				<li v-for="(s, i) in STEPS" :key="s.id">
					<button
						class="flex w-full items-start gap-2.5 rounded-4 px-2 py-1.5 text-left transition-colors"
						:class="
							s.id === current.id ? 'bg-surface-gray-3' : 'hover:bg-surface-gray-2'
						"
						:aria-current="s.id === current.id ? 'step' : undefined"
						@click="go(s.id)"
					>
						<span
							class="mt-0.5 grid size-[1.125rem] shrink-0 place-items-center rounded-full text-2xs font-semibold tabular-nums"
							:class="
								status[s.id].state === 'ok'
									? 'bg-surface-gray-7 text-white'
									: status[s.id].state === 'warn'
									? 'bg-surface-amber-7 text-white'
									: 'bg-surface-gray-2 text-ink-gray-6'
							"
						>
							<span
								v-if="status[s.id].state === 'ok'"
								class="lucide-check size-3"
								aria-hidden="true"
							/>
							<span
								v-else-if="status[s.id].state === 'warn'"
								class="lucide-triangle-alert size-2.5"
								aria-hidden="true"
							/>
							<template v-else>{{ i + 1 }}</template>
						</span>
						<span class="min-w-0 flex-1">
							<span
								class="block text-base"
								:class="
									s.id === current.id ? 'text-ink-gray-9' : 'text-ink-gray-7'
								"
								>{{ s.label }}</span
							>
							<span
								v-if="status[s.id].summary"
								class="mt-0.5 block truncate text-xs"
								:class="
									status[s.id].state === 'warn'
										? 'text-ink-amber-6'
										: 'text-ink-gray-5'
								"
								:title="status[s.id].summary"
								>{{ status[s.id].summary }}</span
							>
						</span>
					</button>
				</li>
			</ol>
		</nav>

		<div class="relative min-h-0 min-w-0 overflow-y-auto">
			<div class="mx-auto max-w-2xl px-3 pb-10 pt-5 sm:px-5">
				<div
					v-if="state.error && !state.loaded"
					class="flex flex-col items-center gap-3 py-16 text-center"
					role="alert"
				>
					<div class="rounded-full bg-surface-red-2 p-3 text-ink-red-5">
						<span class="lucide-triangle-alert size-6" aria-hidden="true" />
					</div>
					<p class="text-base text-ink-gray-8">{{ state.error }}</p>
					<Button label="Retry" icon-left="lucide-refresh-cw" @click="start" />
				</div>
				<div v-else-if="!state.loaded" class="space-y-4" aria-busy="true">
					<div class="h-8 w-1/2 animate-pulse rounded-4 bg-surface-gray-2" />
					<div class="h-40 animate-pulse rounded-5 bg-surface-gray-2" />
				</div>
				<component :is="parts[current.id]" v-else :key="current.id" />
			</div>
		</div>

		<aside class="hidden border-l border-outline-gray-1 lg:block" aria-label="Map preview">
			<PreviewMap
				:points="preview.points"
				:shape="preview.shape"
				:pin="preview.pin"
				:pickable="preview.pickable"
				@pick="(p) => preview.onPick?.(p)"
			/>
		</aside>
	</div>
</template>
