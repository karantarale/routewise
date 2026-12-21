<script setup>
// One service job: facts, its place on a route, history and comments. Edits use the same API as Dispatch.
import {
	Avatar,
	Badge,
	Breadcrumbs,
	Button,
	Dropdown,
	PageHeader,
	TabButtons,
	Textarea,
	toast,
} from "frappe-ui";
import { computed, h, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import PriorityLabel from "@/components/PriorityLabel.vue";
import { call } from "@/lib/api";
import { boot } from "@/lib/boot";
import { statusTheme } from "@/lib/colors";
import { fmtDay, fmtDuration, fmtTime } from "@/lib/time";
import { BLOCK_TEXT } from "@/stores/plan";

const props = defineProps({ name: String });
const route = useRoute();
const router = useRouter();
const state = reactive({ data: null, technicians: [], loading: true, error: "", busy: false });
const tab = ref("activity");
const comment = ref("");

watch(() => props.name, load, { immediate: true });

async function load() {
	state.loading = true;
	state.error = "";
	try {
		state.data = await call("routewise.api.jobs.get_job", { name: props.name }, { get: true });
		const depot = state.data.job.depot;
		state.technicians = (
			await call(
				"routewise.api.jobs.list_technicians",
				{ date: state.data.job.job_date, depot },
				{ get: true }
			)
		).filter((t) => t.active);
	} catch (e) {
		state.error = e.message;
	} finally {
		state.loading = false;
	}
}

const job = computed(() => state.data?.job);
const plan = computed(() => state.data?.plan);
const onRoute = computed(() => state.data?.route);
const editable = computed(() => plan.value && plan.value.status !== "Planning");
const backTo = computed(() => ({
	path: "/jobs",
	query: { date: route.query.date || job.value?.job_date, depot: route.query.depot },
}));

const STEPS = ["Scheduled", "On the way", "On site", "Done"];
const stepIndex = computed(() => STEPS.indexOf(job.value?.live));
const DOT = {
	Planned: "bg-surface-gray-5",
	Scheduled: "bg-surface-gray-5",
	"On the way": "bg-surface-blue-7",
	"On site": "bg-surface-blue-7",
	Done: "bg-surface-green-7",
	"Could not do": "bg-surface-red-7",
	"Not planned": "bg-surface-amber-7",
};

async function edit(method, args, done) {
	state.busy = true;
	try {
		const r = await call(`routewise.api.edit.${method}`, {
			plan: plan.value.name,
			revision: plan.value.revision,
			jobs: [props.name],
			...args,
		});
		if (!r.ok) {
			const why = [
				...new Set((r.blocked || []).map((b) => BLOCK_TEXT[b.code] || b.code)),
			].join(", ");
			toast.error(`Not possible: ${why}`);
		} else toast.success(done);
		await load();
	} catch (e) {
		toast.error(e.message);
		await load();
	} finally {
		state.busy = false;
	}
}

const dot = (color) => () =>
	h("span", { class: "size-2 rounded-full", style: { background: color } });
const techOptions = computed(() => [
	{
		group: onRoute.value ? "Move to" : "Place with",
		options: state.technicians
			.filter((t) => t.name !== job.value?.technician)
			.map((t) => ({
				label: t.technician_name,
				prefix: dot(t.color),
				onClick: () =>
					edit("move_jobs", { to_technician: t.name }, `Moved to ${t.technician_name}`),
			})),
	},
	...(onRoute.value
		? [
				{
					group: "",
					options: [
						{
							label: "Remove from plan",
							icon: "lucide-circle-minus",
							theme: "red",
							onClick: () => edit("remove_jobs", {}, "Removed from the plan"),
						},
					],
				},
		  ]
		: []),
]);

const desk = (doctype, name) =>
	window.open(`/desk/${doctype.toLowerCase().replace(/ /g, "-")}/${name}`, "_blank");
async function copyTracking() {
	try {
		await navigator.clipboard.writeText(
			await call("routewise.api.board.tracking_link", { job: props.name })
		);
		toast.success("Tracking link copied");
	} catch (e) {
		toast.error(e.message);
	}
}
const moreOptions = computed(() => [
	{
		label: "Show on Dispatch",
		icon: "lucide-route",
		onClick: () =>
			router.push({
				path: "/dispatch",
				query: { date: job.value.job_date, job: props.name },
			}),
	},
	{
		label: "Open in Desk",
		icon: "lucide-external-link",
		onClick: () => desk("Service Job", props.name),
	},
	...(job.value?.source_name
		? [
				{
					label: `Open ${job.value.source_name}`,
					icon: "lucide-file-text",
					onClick: () => desk(job.value.source_doctype, job.value.source_name),
				},
		  ]
		: []),
	{ label: "Copy tracking link", icon: "lucide-link", onClick: copyTracking },
]);

const call_ = () => (window.location.href = `tel:${job.value.contact_phone}`);
const mapsLink = computed(() =>
	job.value?.lat
		? `https://www.google.com/maps/search/?api=1&query=${job.value.lat},${job.value.lng}`
		: ""
);

const ACTIVITY_TEXT = {
	created: (e) => e.text,
	status: (e) => `set status to ${e.text}`,
	technician: (e) => `gave it to ${e.text}`,
	job_date: (e) => `moved it to ${fmtDay(e.text)}`,
};
const ago = (at) => {
	const min = Math.round((Date.now() - new Date(at.replace(" ", "T")).getTime()) / 60000);
	if (min < 1) return "just now";
	if (min < 60) return `${min} min ago`;
	if (min < 60 * 24) return `${Math.round(min / 60)} h ago`;
	return fmtDay(at.slice(0, 10));
};
const plain = (html) => new DOMParser().parseFromString(html || "", "text/html").body.textContent;

async function addComment() {
	try {
		await call("frappe.desk.form.utils.add_comment", {
			reference_doctype: "Service Job",
			reference_name: props.name,
			content: comment.value,
			comment_email: boot.user,
			comment_by: boot.fullname || boot.user,
		});
		comment.value = "";
		load();
	} catch (e) {
		toast.error(e.message);
	}
}
const tabs = computed(() => [
	{ label: "Activity", value: "activity" },
	{
		label: `Proof${state.data?.proof.photos ? ` · ${state.data.proof.photos}` : ""}`,
		value: "proof",
	},
]);
</script>

<template>
	<PageHeader>
		<div class="min-w-0 flex-1">
			<Breadcrumbs :items="[{ label: 'Service jobs', route: backTo }, { label: name }]" />
		</div>
		<div v-if="job" class="flex shrink-0 items-center gap-1">
			<Button
				variant="ghost"
				icon="lucide-chevron-up"
				aria-label="Previous job"
				:disabled="!state.data.siblings.prev"
				@click="
					router.push({ path: `/jobs/${state.data.siblings.prev}`, query: route.query })
				"
			/>
			<Button
				variant="ghost"
				icon="lucide-chevron-down"
				aria-label="Next job"
				:disabled="!state.data.siblings.next"
				@click="
					router.push({ path: `/jobs/${state.data.siblings.next}`, query: route.query })
				"
			/>
			<span
				class="mx-1 inline-flex h-7 items-center gap-1.5 rounded bg-surface-gray-2 px-2.5 text-base text-ink-gray-8 max-sm:hidden"
			>
				<span class="size-2 rounded-full" :class="DOT[job.live]" aria-hidden="true" />{{
					job.live
				}}
			</span>
			<Dropdown :options="moreOptions" align="end">
				<Button variant="ghost" icon="lucide-ellipsis" aria-label="More actions" />
			</Dropdown>
		</div>
	</PageHeader>

	<div v-if="state.loading && !job" class="flex gap-6 p-5" aria-busy="true">
		<div class="flex-1 space-y-3">
			<div class="h-8 w-1/2 animate-pulse rounded-4 bg-surface-gray-2" />
			<div class="h-40 animate-pulse rounded-5 bg-surface-gray-2" />
		</div>
		<div class="h-80 w-[22rem] animate-pulse rounded-5 bg-surface-gray-2 max-md:hidden" />
	</div>

	<div v-else-if="state.error" class="flex flex-col items-center gap-3 py-20 text-center">
		<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
			<span class="lucide-file-x size-6" aria-hidden="true" />
		</div>
		<p class="text-base-medium text-ink-gray-8">This job could not be opened</p>
		<p class="text-sm text-ink-gray-5">{{ state.error }}</p>
		<Button label="Back to service jobs" class="mt-1" @click="router.push(backTo)" />
	</div>

	<div v-else-if="job" class="flex min-h-0 flex-1 max-md:flex-col md:h-[calc(100dvh-3rem)]">
		<aside
			class="shrink-0 overflow-y-auto border-outline-gray-1 md:order-2 md:w-[22rem] md:border-s"
		>
			<div class="px-5 pb-4 pt-5">
				<h1 class="text-xl-semibold text-ink-gray-9">
					{{ job.customer_name || job.customer || job.name }}
				</h1>
				<p class="mt-1 text-p-sm text-ink-gray-5">
					{{ job.address_text || "No address" }}
				</p>
				<div class="mt-3 flex flex-wrap gap-2">
					<Button
						v-if="job.contact_phone"
						size="sm"
						variant="subtle"
						icon-left="lucide-phone"
						label="Call"
						@click="call_"
					/>
					<Button
						v-if="mapsLink"
						size="sm"
						variant="subtle"
						icon-left="lucide-map"
						label="Map"
						:href="mapsLink"
					/>
					<Button
						size="sm"
						variant="subtle"
						icon="lucide-link"
						aria-label="Copy tracking link"
						tooltip="Copy tracking link"
						@click="copyTracking"
					/>
				</div>
			</div>

			<section class="border-t border-outline-gray-1 px-5 py-3">
				<h2 class="flex h-7 items-center text-sm-medium text-ink-gray-8">Schedule</h2>
				<dl class="-mx-2 mt-1 grid grid-cols-[6.5rem_minmax(0,1fr)] items-center gap-y-1">
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">Date</dt>
					<dd class="px-2 text-base text-ink-gray-8">
						{{ job.job_date ? fmtDay(job.job_date) : "Not set" }}
					</dd>
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">
						Technician
					</dt>
					<dd class="min-w-0">
						<Dropdown
							v-if="editable && techOptions[0].options.length"
							:options="techOptions"
						>
							<Button
								variant="ghost"
								:label="job.technician_name || 'Not planned'"
								:loading="state.busy"
								icon-right="lucide-chevron-down"
							>
								<template #prefix>
									<Avatar
										v-if="job.technician"
										:label="job.technician_name"
										size="xs"
									/>
									<span
										v-else
										class="lucide-user size-4 text-ink-gray-5"
										aria-hidden="true"
									/>
								</template>
							</Button>
						</Dropdown>
						<span v-else class="px-2 text-base text-ink-gray-8">{{
							job.technician_name || "Not planned"
						}}</span>
					</dd>
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">Arrive</dt>
					<dd
						class="px-2 text-base tabular-nums"
						:class="job.late_min > 0 ? 'text-ink-red-5' : 'text-ink-gray-8'"
					>
						{{ job.arrive ? `${fmtTime(job.arrive)}–${fmtTime(job.finish)}` : "—"
						}}<template v-if="job.late_min > 0">
							· {{ job.late_min }} min late</template
						>
					</dd>
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">
						Time window
					</dt>
					<dd class="px-2 text-base tabular-nums text-ink-gray-8">
						{{
							job.window_from
								? `${fmtTime(job.window_from)}–${fmtTime(job.window_to)}`
								: "Any time"
						}}
					</dd>
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">Duration</dt>
					<dd class="px-2 text-base text-ink-gray-8">
						{{ fmtDuration(job.duration_min) }}
					</dd>
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">Locked</dt>
					<dd class="flex items-center gap-2 px-2 text-base text-ink-gray-8">
						{{ job.locked ? "Yes, the planner keeps it" : "No" }}
						<Button
							v-if="editable && onRoute"
							size="sm"
							variant="ghost"
							:label="job.locked ? 'Unlock' : 'Lock'"
							@click="
								edit(
									'set_locked',
									{ locked: !job.locked },
									job.locked ? 'Unlocked' : 'Locked'
								)
							"
						/>
					</dd>
				</dl>
			</section>

			<section class="border-t border-outline-gray-1 px-5 py-3 pb-10">
				<h2 class="flex h-7 items-center text-sm-medium text-ink-gray-8">Job</h2>
				<dl class="-mx-2 mt-1 grid grid-cols-[6.5rem_minmax(0,1fr)] items-center gap-y-1">
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">Type</dt>
					<dd class="px-2 text-base text-ink-gray-8">{{ job.job_type || "—" }}</dd>
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">Priority</dt>
					<dd class="px-2"><PriorityLabel :priority="job.priority" /></dd>
					<template v-if="job.skills.length">
						<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">
							Skills
						</dt>
						<dd class="flex flex-wrap gap-1 px-2 py-1">
							<Badge v-for="s in job.skills" :key="s" :label="s" variant="outline" />
						</dd>
					</template>
					<template v-if="job.source_name">
						<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">From</dt>
						<dd class="px-2">
							<a
								class="text-base text-ink-blue-link hover:underline"
								:href="`/desk/${job.source_doctype
									.toLowerCase()
									.replace(/ /g, '-')}/${job.source_name}`"
								target="_blank"
								>{{ job.source_name }}</a
							>
						</dd>
					</template>
					<dt class="flex h-7 items-center pl-2 text-base text-ink-gray-5">Depot</dt>
					<dd class="truncate px-2 text-base text-ink-gray-8">{{ job.depot || "—" }}</dd>
				</dl>
			</section>
		</aside>

		<div class="flex min-w-0 flex-1 flex-col md:order-1">
			<div
				class="flex h-12 shrink-0 items-center border-b border-outline-gray-1 px-3 sm:px-5"
			>
				<TabButtons v-model="tab" :options="tabs" />
			</div>
			<div class="min-h-0 flex-1 overflow-y-auto">
				<div class="max-w-[720px] px-3 pb-10 pt-5 sm:px-5">
					<template v-if="tab === 'activity'">
						<section v-if="onRoute && stepIndex >= 0" class="mb-8">
							<ol class="grid grid-cols-4">
								<li
									v-for="(s, i) in STEPS"
									:key="s"
									class="relative flex flex-col items-start gap-2"
								>
									<span
										v-if="i < STEPS.length - 1"
										class="absolute left-4 right-0 top-[7px] h-0.5 rounded-full"
										:class="
											i < stepIndex
												? 'bg-surface-gray-7'
												: 'bg-surface-gray-2'
										"
										aria-hidden="true"
									/>
									<span
										class="relative z-[1] grid size-4 place-items-center rounded-full"
										:class="
											i < stepIndex
												? 'bg-surface-gray-7 text-ink-white'
												: i === stepIndex
												? 'bg-surface-base ring-[5px] ring-inset ring-outline-gray-5'
												: 'bg-surface-gray-2'
										"
									>
										<span
											v-if="i < stepIndex"
											class="lucide-check size-2.5"
											aria-hidden="true"
										/>
									</span>
									<span
										class="text-sm"
										:class="
											i <= stepIndex ? 'text-ink-gray-8' : 'text-ink-gray-5'
										"
										>{{ s }}</span
									>
								</li>
							</ol>
						</section>
						<div
							v-else-if="job.live === 'Could not do'"
							class="mb-8 flex items-center gap-2 rounded-5 bg-surface-red-2 p-3 text-base text-ink-red-6"
						>
							<span class="lucide-circle-x size-4" aria-hidden="true" />The
							technician could not do this job.
						</div>

						<section v-if="onRoute" class="mb-8">
							<h2 class="mb-2 text-sm text-ink-gray-5">
								Stop {{ onRoute.number }} of {{ onRoute.count }} on
								{{ onRoute.technician_name }}'s route<template
									v-if="!onRoute.published"
								>
									· not published yet</template
								>
							</h2>
							<ol
								class="relative space-y-1 before:absolute before:bottom-4 before:left-[0.95rem] before:top-4 before:w-px before:bg-surface-gray-3"
							>
								<li v-for="s in onRoute.stops" :key="s.service_job">
									<router-link
										:to="{
											path: `/jobs/${s.service_job}`,
											query: route.query,
										}"
										class="relative flex h-11 items-center gap-3 rounded-4 px-2 transition-colors"
										:class="
											s.service_job === name
												? 'bg-surface-gray-2'
												: 'hover:bg-surface-gray-1'
										"
									>
										<span
											class="grid size-[1.125rem] shrink-0 place-items-center rounded-full text-2xs font-semibold text-white"
											:style="{ background: onRoute.color }"
											>{{ s.number }}</span
										>
										<span
											class="min-w-0 flex-1 truncate text-base"
											:class="
												s.service_job === name
													? 'font-medium text-ink-gray-9'
													: 'text-ink-gray-7'
											"
											>{{ s.customer_name }}</span
										>
										<span
											v-if="s.leg_drive_min"
											class="text-sm text-ink-gray-5"
											>{{ fmtDuration(s.leg_drive_min) }} drive</span
										>
										<span
											class="w-16 text-right text-sm tabular-nums text-ink-gray-7"
											>{{ fmtTime(s.arrive) }}</span
										>
									</router-link>
								</li>
							</ol>
						</section>

						<div v-if="job.description" class="mb-4 rounded-5 bg-surface-gray-2 p-4">
							<div class="flex items-center gap-1.5 text-sm text-ink-gray-5">
								<span class="lucide-sticky-note size-3.5" aria-hidden="true" />What
								to do
							</div>
							<p class="mt-1.5 whitespace-pre-line text-p-base text-ink-gray-8">
								{{ job.description }}
							</p>
						</div>
						<div v-if="job.notes" class="mb-6 rounded-5 bg-surface-gray-2 p-4">
							<div class="flex items-center gap-1.5 text-sm text-ink-gray-5">
								<span
									class="lucide-message-square-text size-3.5"
									aria-hidden="true"
								/>Technician's notes
							</div>
							<p class="mt-1.5 whitespace-pre-line text-p-base text-ink-gray-8">
								{{ job.notes }}
							</p>
						</div>

						<ol class="mt-6 space-y-4 border-s border-outline-gray-2 ps-5">
							<li
								v-for="(e, i) in state.data.activity"
								:key="i"
								class="relative flex items-baseline gap-2 text-base"
							>
								<span
									class="absolute -left-[1.4rem] top-1.5 size-2 rounded-full bg-surface-gray-5"
									aria-hidden="true"
								/>
								<span class="min-w-0 flex-1">
									<span class="text-ink-gray-8">{{ e.by_name }}</span>
									<template v-if="e.kind === 'comment'">
										<span class="ms-1 text-ink-gray-5">commented</span>
										<span
											class="mt-1 block whitespace-pre-line rounded-4 bg-surface-gray-1 px-3 py-2 text-p-base text-ink-gray-8"
											>{{ plain(e.text) }}</span
										>
									</template>
									<span v-else class="ms-1 text-ink-gray-5">{{
										ACTIVITY_TEXT[e.kind](e)
									}}</span>
								</span>
								<span class="shrink-0 text-sm text-ink-gray-5" :title="e.at">{{
									ago(e.at)
								}}</span>
							</li>
						</ol>
						<div class="mt-8 flex items-start gap-3">
							<Avatar :label="boot.fullname || boot.user" size="md" />
							<div class="flex-1 space-y-2">
								<Textarea
									v-model="comment"
									placeholder="Add a comment"
									:rows="2"
								/>
								<div class="flex justify-end">
									<Button
										variant="solid"
										theme="gray"
										label="Comment"
										:disabled="!comment.trim()"
										@click="addComment"
									/>
								</div>
							</div>
						</div>
					</template>

					<div v-else class="flex flex-col items-center gap-3 py-16 text-center">
						<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
							<span class="lucide-camera size-6" aria-hidden="true" />
						</div>
						<template v-if="state.data.proof.photos || state.data.proof.signed">
							<p class="text-base-medium text-ink-gray-8">
								{{ state.data.proof.photos }} photo{{
									state.data.proof.photos === 1 ? "" : "s"
								}}<template v-if="state.data.proof.signed">
									and a signature<template v-if="job.signed_by">
										by {{ job.signed_by }}</template
									></template
								>
							</p>
							<Button
								label="See them in Desk"
								icon-right="lucide-external-link"
								class="mt-1"
								@click="desk('Service Job', name)"
							/>
						</template>
						<template v-else>
							<p class="text-base-medium text-ink-gray-8">No photos yet</p>
							<p class="text-sm text-ink-gray-5">
								The technician adds them from the app.
							</p>
						</template>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>
