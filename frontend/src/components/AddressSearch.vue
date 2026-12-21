<script setup>
import { ref } from "vue";
import { call } from "@/lib/api";

defineProps({ placeholder: { type: String, default: "Search an address…" } });
const emit = defineEmits(["pick"]);
const q = ref("");
const results = ref([]);
const busy = ref(false);
let timer;

function onInput() {
	clearTimeout(timer);
	if (q.value.trim().length < 3) return (results.value = []);
	timer = setTimeout(async () => {
		busy.value = true;
		try {
			results.value = await call(
				"routewise.api.setup.search_address",
				{ q: q.value },
				{ get: true }
			);
		} catch (e) {
			results.value = [];
		} finally {
			busy.value = false;
		}
	}, 350);
}
function pick(r) {
	q.value = r.label;
	results.value = [];
	emit("pick", r);
}
</script>

<template>
	<div class="relative">
		<span
			class="lucide-search size-3.5 shrink-0 pointer-events-none absolute left-2 top-[7px] text-ink-gray-5"
			aria-hidden="true"
		/>
		<input
			v-model="q"
			type="search"
			:placeholder="placeholder"
			class="form-input w-full pl-7"
			autocomplete="off"
			aria-label="Address"
			@input="onInput"
		/>
		<ul
			v-if="results.length"
			class="absolute z-20 mt-1 max-h-64 w-full overflow-auto rounded-lg bg-surface-modal p-1.5 shadow-2xl ring-1 ring-black/5"
		>
			<li v-for="r in results" :key="r.label + r.lat">
				<button
					class="block w-full rounded px-2 py-1.5 text-left text-base text-ink-gray-8 hover:bg-surface-gray-3"
					@click="pick(r)"
				>
					{{ r.label }}
				</button>
			</li>
		</ul>
		<p v-else-if="busy" class="mt-1 text-xs text-ink-gray-5">Searching…</p>
	</div>
</template>
