<script setup>
import { Badge, Button, Dropdown, Tooltip, toast } from "frappe-ui";
import { computed, h } from "vue";
import { call } from "@/lib/api";
import { statusTheme } from "@/lib/colors";
import { fmtTime } from "@/lib/time";
import PriorityLabel from "./PriorityLabel.vue";

const props = defineProps({
	job: Object,
	stop: Object,
	tech: String,
	technicians: Array,
	colors: Object,
	readonly: Boolean,
});
const emit = defineEmits(["close", "lock", "remove", "move"]);

const techName = (id) => {
	const t = (props.technicians || []).find((x) => x.name === id);
	return t?.technician_name || id;
};
const status = computed(() => {
	if (!props.tech) return "Not planned";
	const s = props.stop?.done_status;
	return s === "Arrived" ? "On site" : s || "Scheduled";
});

const moveOptions = computed(() =>
	(props.technicians || [])
		.filter((t) => t.name !== props.tech)
		.map((t) => ({
			label: t.technician_name || t.name,
			slots: {
				prefix: () =>
					h("span", {
						class: "size-2 shrink-0 rounded-full",
						style: { background: props.colors[t.name] },
					}),
			},
			onClick: () => emit("move", t.name),
		}))
);

const more = computed(() => [
	{
		label: "Open in Desk",
		icon: "lucide-external-link",
		onClick: () => window.open(`/desk/service-job/${props.job.name}`, "_blank"),
	},
	...(props.tech
		? [
				{
					label: "Copy tracking link",
					icon: "lucide-link",
					onClick: copyTrackingLink,
				},
		  ]
		: []),
	...(props.job?.contact_phone
		? [
				{
					label: `Call ${props.job.contact_phone}`,
					icon: "lucide-phone",
					onClick: () => (window.location.href = `tel:${props.job.contact_phone}`),
				},
		  ]
		: []),
	...(props.tech && !props.readonly
		? [
				{
					label: "Remove from plan",
					icon: "lucide-circle-minus",
					theme: "red",
					onClick: () => emit("remove"),
				},
		  ]
		: []),
]);

// For a customer who calls: the same page the messages link to.
async function copyTrackingLink() {
	try {
		const link = await call("routewise.api.board.tracking_link", { job: props.job.name });
		await navigator.clipboard.writeText(link);
		toast.success("Tracking link copied");
	} catch (e) {
		toast.error(e.message || "Could not copy the link.");
	}
}
</script>

<template>
	<Transition
		enter-active-class="transition duration-150 ease-out"
		enter-from-class="translate-y-1 opacity-0"
		leave-active-class="transition duration-100 ease-in"
		leave-to-class="opacity-0"
	>
		<aside
			v-if="job"
			class="glass absolute right-3 top-14 z-20 w-[22rem] max-w-[calc(100%-1.5rem)] rounded-6"
			role="dialog"
			:aria-label="job.customer_name || job.name"
		>
			<div class="flex items-center gap-2 px-4 pt-3">
				<span
					v-if="tech"
					class="size-2.5 shrink-0 rounded-full"
					:style="{ background: colors[tech] }"
					aria-hidden="true"
				/>
				<span class="truncate text-sm text-ink-gray-5">{{
					tech ? techName(tech) : "Not planned"
				}}</span>
				<Button
					variant="ghost"
					size="sm"
					icon="lucide-x"
					aria-label="Close"
					class="-mr-2 ml-auto"
					@click="emit('close')"
				/>
			</div>
			<div class="px-4 pt-1">
				<h2 class="truncate text-lg-semibold text-ink-gray-9">
					{{ job.customer_name || job.name }}
				</h2>
				<p class="mt-1 truncate text-sm text-ink-gray-5">
					{{ [job.job_type, job.name].filter(Boolean).join(" · ") }}
				</p>
			</div>

			<dl
				class="mt-3 grid grid-cols-[5.5rem_minmax(0,1fr)] items-center gap-y-2 border-t border-outline-gray-2 px-4 py-3 text-base"
			>
				<dt class="text-ink-gray-5">Status</dt>
				<dd class="flex items-center gap-2">
					<Badge :label="status" :theme="statusTheme(status)" variant="subtle" />
					<span v-if="stop?.late_min" class="text-sm text-ink-red-5"
						>{{ stop.late_min }} min late</span
					>
				</dd>
				<template v-if="stop">
					<dt class="text-ink-gray-5">Arrive</dt>
					<dd
						class="tabular-nums"
						:class="stop.warnings ? 'text-ink-red-5' : 'text-ink-gray-8'"
					>
						{{ fmtTime(stop.arrive) }}–{{ fmtTime(stop.finish) }}
					</dd>
				</template>
				<dt class="text-ink-gray-5">Window</dt>
				<dd class="tabular-nums text-ink-gray-8">
					{{
						job.window_from
							? `${fmtTime(job.window_from)}–${fmtTime(job.window_to)}`
							: "Any time"
					}}
					<span v-if="stop?.warnings" class="text-ink-red-5"> · missed</span>
				</dd>
				<dt class="text-ink-gray-5">Duration</dt>
				<dd class="text-ink-gray-8">{{ job.duration_min }} min</dd>
				<template v-if="job.priority">
					<dt class="text-ink-gray-5">Priority</dt>
					<dd><PriorityLabel :priority="job.priority" /></dd>
				</template>
				<template v-if="job.skills?.length">
					<dt class="text-ink-gray-5">Skills</dt>
					<dd class="flex flex-wrap gap-1">
						<Badge v-for="s in job.skills" :key="s" :label="s" variant="outline" />
					</dd>
				</template>
			</dl>

			<div class="flex items-center gap-2 border-t border-outline-gray-2 px-4 py-3">
				<Dropdown v-if="!readonly" :options="moveOptions">
					<Button
						variant="subtle"
						:label="tech ? 'Move to' : 'Place with'"
						icon-left="lucide-arrow-right-left"
						icon-right="lucide-chevron-down"
					/>
				</Dropdown>
				<Tooltip
					v-if="tech && !readonly"
					:text="stop?.locked ? 'Unlock' : 'Lock: re-plan keeps it'"
				>
					<Button
						variant="subtle"
						:icon="stop?.locked ? 'lucide-lock' : 'lucide-lock-open'"
						:aria-label="stop?.locked ? 'Unlock' : 'Lock'"
						@click="emit('lock', !stop?.locked)"
					/>
				</Tooltip>
				<Dropdown :options="more" align="end">
					<Button
						variant="ghost"
						icon="lucide-ellipsis"
						aria-label="More actions"
						class="ml-auto"
					/>
				</Dropdown>
			</div>
		</aside>
	</Transition>
</template>
