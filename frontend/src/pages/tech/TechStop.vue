<script setup>
import { Badge, BottomSheet, Button, Dropdown, Textarea, TextInput, toast } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import SignaturePad from "@/components/SignaturePad.vue";
import { shrink } from "@/lib/photo";
import { navLinks } from "@/lib/navigate";
import { statusTheme } from "@/lib/colors";
import { fmtTime } from "@/lib/time";
import PriorityLabel from "@/components/PriorityLabel.vue";
import { useTechRoute } from "@/stores/techRoute";
import TechShell from "./TechShell.vue";

const props = defineProps({ seq: String });
const router = useRouter();
const tr = useTechRoute();
const stop = computed(() => tr.stops.value.find((s) => String(s.seq) === props.seq));
const job = computed(() => stop.value?.job || {});
const note = ref("");
const reason = ref("");
const late = ref(0);
const REASONS = [
	"Customer not home",
	"Cannot access the site",
	"Missing parts",
	"Needs another visit",
	"Other",
];

// Opened straight from a link or a reload: the route is not loaded yet
onMounted(tr.ensure);

const proof = computed(() => stop.value?.proof || { photos: 0, signed: false });
const signing = ref(false);
const signature = ref("");
const signedBy = ref("");

async function addPhoto(e) {
	const file = e.target.files?.[0];
	e.target.value = "";
	if (!file) return;
	try {
		await tr.addProof(props.seq, "photo", await shrink(file));
	} catch (err) {
		toast.error("That picture could not be read.");
	}
}

async function finish(status) {
	if (status === "Could not do" && !reason.value) return toast.error("Pick a reason first.");
	if (status === "Done" && signature.value)
		await tr.addProof(props.seq, "signature", signature.value, signedBy.value);
	await tr.setStatus(
		props.seq,
		status,
		status === "Could not do" ? `${reason.value}. ${note.value}`.trim() : note.value
	);
	router.replace("/tech");
}
const cantOpen = ref(false);
const index = computed(() => tr.jobStops?.value?.indexOf(stop.value) + 1 || stop.value?.seq);
const status = computed(() => {
	const s = stop.value?.done_status;
	return s === "Arrived" ? "On site" : s || "Scheduled";
});
const navOptions = computed(() =>
	stop.value
		? navLinks(stop.value.lat, stop.value.lng).map((l) => ({
				label: l.label,
				icon: "lucide-external-link",
				onClick: () => window.open(l.href, "_blank", "noopener"),
		  }))
		: []
);
const lateOptions = [15, 30, 60].map((m) => ({
	label: `${m} min late`,
	icon: "lucide-clock",
	onClick: () => sendLate(m),
}));
const call = () => (window.location.href = `tel:${job.value.contact_phone}`);
function cantDo() {
	reason.value = "";
	cantOpen.value = true;
}
async function confirmCant() {
	cantOpen.value = false;
	await finish("Could not do");
}
async function sendLate(min) {
	late.value = min;
	// The update waits in the queue without signal, like a status change
	const sent = await tr.runningLate(props.seq, min);
	if (sent) toast.success(`Dispatch knows you are ${min} min late.`);
	else toast.info(`Saved. Dispatch is told you are ${min} min late when the update is sent.`);
}
</script>

<template>
	<TechShell
		:title="job.customer_name || stop?.job_id || 'Stop'"
		:subtitle="stop ? `Stop ${index}${job.job_type ? ` · ${job.job_type}` : ''}` : ''"
		back="/tech"
	>
		<template #actions>
			<Button
				v-if="job.contact_phone"
				variant="ghost"
				size="lg"
				icon="lucide-phone"
				aria-label="Call customer"
				@click="call"
			/>
		</template>

		<div
			v-if="!stop && (tr.state.loading || !tr.state.loaded)"
			class="space-y-3 p-4"
			aria-busy="true"
		>
			<div class="h-32 animate-pulse rounded-5 bg-surface-gray-2" />
			<div class="h-24 animate-pulse rounded-5 bg-surface-gray-2" />
		</div>
		<div v-else-if="!stop" class="flex flex-col items-center gap-3 px-6 py-20 text-center">
			<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
				<span class="lucide-map-pin-off size-6" aria-hidden="true" />
			</div>
			<p class="text-base-medium text-ink-gray-8">This stop is no longer on your route</p>
			<Button label="Back to today" @click="router.push('/tech')" />
		</div>

		<div v-else class="px-4 pb-6 pt-4">
			<div class="flex items-center gap-2">
				<Badge :label="status" :theme="statusTheme(status)" variant="subtle" />
				<span v-if="late" class="text-sm text-ink-amber-6"
					>Running {{ late }} min late</span
				>
			</div>
			<p v-if="job.description" class="mt-3 text-p-base text-ink-gray-8">
				{{ job.description }}
			</p>

			<dl
				class="mt-4 grid grid-cols-[5.5rem_minmax(0,1fr)] rounded-5 bg-surface-elevation-1 px-4 py-1 shadow-sm"
			>
				<dt class="flex min-h-10 items-center text-base text-ink-gray-5">Arrive</dt>
				<dd class="flex min-h-10 items-center text-base tabular-nums text-ink-gray-8">
					{{ fmtTime(stop.arrive)
					}}<template v-if="job.window_from">
						· window {{ fmtTime(job.window_from) }}–{{
							fmtTime(job.window_to)
						}}</template
					>
				</dd>
				<dt class="flex min-h-10 items-center text-base text-ink-gray-5">Duration</dt>
				<dd class="flex min-h-10 items-center text-base text-ink-gray-8">
					{{ job.duration_min }} min
				</dd>
				<dt class="flex min-h-10 items-center text-base text-ink-gray-5">Address</dt>
				<dd class="flex min-h-10 items-center py-2 text-base text-ink-gray-8">
					{{ job.address_text }}
				</dd>
				<template v-if="job.priority">
					<dt class="flex min-h-10 items-center text-base text-ink-gray-5">Priority</dt>
					<dd class="flex min-h-10 items-center">
						<PriorityLabel :priority="job.priority" />
					</dd>
				</template>
			</dl>

			<div class="mt-3 grid grid-cols-2 gap-2">
				<Dropdown :options="navOptions">
					<Button
						size="lg"
						variant="subtle"
						icon-left="lucide-navigation"
						label="Navigate"
						class="w-full"
					/>
				</Dropdown>
				<Button
					size="lg"
					variant="subtle"
					icon-left="lucide-signpost"
					label="Directions"
					@click="router.push(`/tech/directions/${stop.seq}`)"
				/>
				<div class="col-span-2">
					<Dropdown :options="lateOptions" class="w-full">
						<Button
							size="lg"
							variant="subtle"
							icon-left="lucide-clock-alert"
							:label="late ? `Running ${late} min late` : 'Running late'"
							class="w-full"
						/>
					</Dropdown>
				</div>
			</div>

			<section class="mt-6">
				<Textarea
					id="note"
					v-model="note"
					label="Notes"
					:rows="3"
					placeholder="What was done? Anything the office should know?"
				/>
			</section>

			<section class="mt-6">
				<h2 class="text-sm text-ink-gray-5">Proof</h2>
				<div class="mt-2 grid grid-cols-2 gap-2">
					<label
						class="relative flex h-24 cursor-pointer flex-col items-center justify-center gap-1.5 rounded-5 border border-dashed border-outline-gray-3 text-sm text-ink-gray-6 active:bg-surface-gray-1"
					>
						<span class="lucide-camera size-5" aria-hidden="true" />
						{{
							proof.photos
								? `${proof.photos} photo${proof.photos > 1 ? "s" : ""} · add`
								: "Add photo"
						}}
						<input
							type="file"
							accept="image/*"
							capture="environment"
							class="sr-only"
							@change="addPhoto"
						/>
					</label>
					<button
						type="button"
						class="flex h-24 flex-col items-center justify-center gap-1.5 rounded-5 border border-dashed text-sm active:bg-surface-gray-1"
						:class="
							signature || proof.signed
								? 'border-outline-green-3 text-ink-green-6'
								: 'border-outline-gray-3 text-ink-gray-6'
						"
						:aria-expanded="signing"
						@click="signing = !signing"
					>
						<span
							class="size-5"
							:class="
								signature || proof.signed ? 'lucide-check' : 'lucide-signature'
							"
							aria-hidden="true"
						/>
						{{ signature || proof.signed ? "Signed" : "Signature" }}
					</button>
				</div>
				<div v-if="signing" class="mt-3 space-y-2">
					<TextInput
						v-model="signedBy"
						size="md"
						maxlength="140"
						autocomplete="off"
						placeholder="Name of the person who signs"
						aria-label="Name of the person who signs"
					/>
					<SignaturePad @change="(d) => (signature = d)" />
					<p class="text-xs text-ink-gray-5">
						The signature is saved when you tap Done.
					</p>
				</div>
			</section>

			<Button
				variant="ghost"
				theme="red"
				size="lg"
				icon-left="lucide-circle-x"
				label="Could not do it"
				class="mt-6 w-full"
				@click="cantDo"
			/>
		</div>

		<template v-if="stop" #footer>
			<footer
				class="flex shrink-0 gap-2 border-t border-outline-gray-1 bg-surface-base p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]"
			>
				<Button
					v-if="!['On the way', 'Arrived'].includes(stop.done_status)"
					size="lg"
					variant="subtle"
					icon-left="lucide-car"
					label="On my way"
					class="flex-1"
					@click="tr.setStatus(stop.seq, 'On the way')"
				/>
				<Button
					v-else-if="stop.done_status === 'On the way'"
					size="lg"
					variant="subtle"
					icon-left="lucide-map-pin-check"
					label="I have arrived"
					class="flex-1"
					@click="tr.setStatus(stop.seq, 'Arrived')"
				/>
				<Button
					size="lg"
					variant="solid"
					theme="gray"
					icon-left="lucide-circle-check"
					label="Done"
					class="flex-1"
					@click="finish('Done')"
				/>
			</footer>
		</template>

		<BottomSheet v-model:open="cantOpen" title="Why could you not do it?">
			<div class="pb-4">
				<button
					v-for="r in REASONS"
					:key="r"
					class="flex h-11 w-full items-center gap-3 px-4 text-left text-lg text-ink-gray-8 active:bg-surface-gray-2"
					:aria-pressed="reason === r"
					@click="reason = r"
				>
					<span
						class="size-4 shrink-0"
						:class="
							reason === r
								? 'lucide-circle-dot text-ink-gray-9'
								: 'lucide-circle text-ink-gray-4'
						"
						aria-hidden="true"
					/>
					{{ r }}
				</button>
				<div class="px-4 pt-3">
					<Button
						size="lg"
						variant="solid"
						theme="red"
						label="Save: could not do"
						class="w-full"
						:disabled="!reason"
						@click="confirmCant"
					/>
				</div>
			</div>
		</BottomSheet>
	</TechShell>
</template>
