<script setup>
import { Breadcrumbs, Button, PageHeader, toast } from "frappe-ui";
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import AddressSearch from "@/components/AddressSearch.vue";
import PreviewMap from "@/components/PreviewMap.vue";
import { call } from "@/lib/api";

// Opened from a Desk form: /routewise/pin?doctype=Address&name=ADDR-0001
const route = useRoute();
const info = ref(null);
const pin = ref(null);
const saving = ref(false);
const saved = ref(false);

onMounted(async () => {
	info.value = await call(
		"routewise.api.geo.get_pin",
		{ doctype: route.query.doctype, name: route.query.name },
		{ get: true }
	).catch((e) => {
		toast.error(e.message);
		return null;
	});
	if (info.value?.lat) pin.value = [info.value.lat, info.value.lng];
});

const place = (p) => {
	pin.value = [Number(p.lat.toFixed(6)), Number(p.lng.toFixed(6))];
	saved.value = false;
};

async function save() {
	saving.value = true;
	try {
		await call("routewise.api.geo.set_pin", {
			doctype: info.value.doctype,
			name: info.value.name,
			lat: pin.value[0],
			lng: pin.value[1],
		});
		saved.value = true;
		toast.success("Pin saved.");
	} catch (e) {
		toast.error(e.message);
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<PageHeader>
		<Breadcrumbs
			:items="[{ label: 'Map pin' }, { label: info?.label || route.query.name || '' }]"
		/>
		<Button
			variant="solid"
			theme="gray"
			icon-left="lucide-map-pin"
			label="Save pin"
			class="ml-auto"
			:loading="saving"
			:disabled="!pin"
			@click="save"
		/>
	</PageHeader>
	<div class="flex h-full min-h-0 flex-col">
		<div class="flex flex-wrap items-center gap-3 px-3 py-3 sm:px-5">
			<div class="w-full sm:w-96">
				<AddressSearch placeholder="Search to jump to a place" @pick="place" />
			</div>
			<p class="text-sm text-ink-gray-5">
				Click the map to place the pin, then drag it. Automatic lookups never change a pin
				set here.
			</p>
		</div>
		<div
			v-if="saved"
			class="mx-3 mb-3 flex items-center gap-2 rounded-5 bg-surface-green-2 px-3 py-2 text-base text-ink-green-6 sm:mx-5"
			role="status"
		>
			<span class="lucide-circle-check size-4" aria-hidden="true" />
			Saved. You can close this tab and go back to the form.
		</div>
		<div class="min-h-0 flex-1 border-t border-outline-gray-1">
			<PreviewMap :pin="pin" :pickable="true" @pick="place" />
		</div>
	</div>
</template>
