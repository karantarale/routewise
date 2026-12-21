<script setup>
import { Badge, Button, Dropdown, Progress } from "frappe-ui";
import maplibregl from "@/lib/maplibre";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { boot } from "@/lib/boot";
import { BasemapAttribution, basemap, styleFor, transformRequest } from "@/lib/basemap";
import { bounds } from "@/lib/geo";
import { statusTheme, textOn } from "@/lib/colors";
import { navLinks } from "@/lib/navigate";
import { decode } from "@/lib/polyline";
import { dark } from "@/lib/theme";
import { fmtDay, fmtDist, fmtDuration, fmtTime, isoDay } from "@/lib/time";
import { useTechRoute } from "@/stores/techRoute";
import TechShell from "./TechShell.vue";

const tr = useTechRoute();
const { state, jobStops, nextStop, doneCount } = tr;
const el = ref(null);
const navOpen = ref(false);
const showFailed = ref(false);
let map,
	here = null,
	watchId,
	fittedRoute = "";

onMounted(async () => {
	tr.start();
	await tr.load();
	if (navigator.geolocation)
		watchId = navigator.geolocation.watchPosition(
			(p) => {
				here = [p.coords.longitude, p.coords.latitude];
				drawHere();
				tr.reportPosition(p.coords.latitude, p.coords.longitude);
			},
			() => {},
			{ enableHighAccuracy: true }
		);
});
onBeforeUnmount(() => {
	map?.remove();
	if (watchId) navigator.geolocation.clearWatch(watchId);
});

// The map element only exists once a route is loaded, so the map is created then.
async function ensureMap() {
	await nextTick();
	if (map || !el.value) return;
	const style = await styleFor(dark.value);
	if (map || !el.value) return;
	map = new maplibregl.Map({
		container: el.value,
		style,
		center: [0, 20],
		zoom: 2,
		attributionControl: false,
		transformRequest,
	});
	map.addControl(new BasemapAttribution(), "bottom-right");
	map.on("style.load", () => {
		draw();
		drawHere();
	});
}
watch(
	() => state.route,
	async (r) => {
		if (!r) return;
		await ensureMap();
		if (map?.isStyleLoaded()) draw();
	},
	{ deep: true }
);
watch([dark, () => basemap.version], async () => {
	if (map) map.setStyle(await styleFor(dark.value));
});

function draw() {
	const r = state.route;
	if (!r || !map) return;
	const lines = r.stops
		.slice(1)
		.filter((s) => s.shape)
		.map((s) => ({
			type: "Feature",
			geometry: { type: "LineString", coordinates: decode(s.shape) },
		}));
	const pts = r.stops
		.filter((s) => s.type === "Job")
		.map((s, i) => ({
			type: "Feature",
			properties: {
				n: i + 1,
				done: ["Done", "Could not do"].includes(s.done_status) ? 1 : 0,
				next: s === nextStop.value ? 1 : 0,
			},
			geometry: { type: "Point", coordinates: [s.lng, s.lat] },
		}));
	for (const [id, data] of [
		["r-line", lines],
		["r-pts", pts],
	]) {
		const src = map.getSource(id);
		if (src) src.setData({ type: "FeatureCollection", features: data });
		else
			map.addSource(id, {
				type: "geojson",
				data: { type: "FeatureCollection", features: data },
			});
	}
	const color = r.color || "#0072B2";
	if (!map.getLayer("r-casing"))
		map.addLayer({
			id: "r-casing",
			type: "line",
			source: "r-line",
			paint: { "line-color": "#fff", "line-width": 9 },
			layout: { "line-cap": "round", "line-join": "round" },
		});
	if (!map.getLayer("r-line"))
		map.addLayer({
			id: "r-line",
			type: "line",
			source: "r-line",
			paint: { "line-color": color, "line-width": 5 },
			layout: { "line-cap": "round", "line-join": "round" },
		});
	if (!map.getLayer("r-pts"))
		map.addLayer({
			id: "r-pts",
			type: "circle",
			source: "r-pts",
			paint: {
				"circle-radius": ["case", ["==", ["get", "next"], 1], 13, 10],
				"circle-color": ["case", ["==", ["get", "done"], 1], "#8a8f98", color],
				"circle-stroke-width": 3,
				"circle-stroke-color": "#fff",
			},
		});
	// Fit the route once: the page reloads every minute and must not undo the technician's zoom
	if (fittedRoute === r.name) return;
	const all = r.stops.map((s) => [s.lng, s.lat]).filter((p) => p[0]);
	map.resize();
	if (all.length) map.fitBounds(bounds(all), { padding: 40, maxZoom: 15, duration: 0 });
	fittedRoute = r.name;
}

function drawHere() {
	if (!map || !here) return;
	const data = {
		type: "FeatureCollection",
		features: [{ type: "Feature", geometry: { type: "Point", coordinates: here } }],
	};
	if (map.getSource("me")) return map.getSource("me").setData(data);
	map.addSource("me", { type: "geojson", data });
	map.addLayer({
		id: "me",
		type: "circle",
		source: "me",
		paint: {
			"circle-radius": 7,
			"circle-color": "#1a73e8",
			"circle-stroke-width": 3,
			"circle-stroke-color": "#fff",
		},
	});
}

const next = computed(() => nextStop.value);
const finished = (s) => ["Done", "Could not do"].includes(s.done_status);
function badge(s) {
	if (finished(s)) return {};
	const bg = state.route.color || "#0072B2";
	return { background: bg, color: textOn(bg) };
}
const dayLabel = computed(() =>
	!state.route || state.route.date === isoDay(new Date()) ? "Today" : fmtDay(state.route.date)
);
const links = computed(() => (next.value ? navLinks(next.value.lat, next.value.lng) : []));
const navOptions = computed(() =>
	links.value.map((l) => ({
		label: l.label,
		icon: "lucide-external-link",
		onClick: () => window.open(l.href, "_blank", "noopener"),
	}))
);
const call = (phone) => (window.location.href = `tel:${phone}`);
const pct = computed(() =>
	jobStops.value.length ? Math.round((100 * doneCount.value) / jobStops.value.length) : 0
);
const routeEnd = computed(() => {
	const r = state.route;
	return r?.stops?.length ? r.stops[r.stops.length - 1].arrive : null;
});
const label = (s) => s.job?.customer_name || s.job_id;
const failedText = (f) =>
	f.method === "update_stop_status"
		? f.args.status
		: f.method === "add_proof"
		? f.args.kind === "photo"
			? "Photo"
			: "Signature"
		: `Running ${f.args.minutes} min late`;

function logout() {
	const n = state.pending;
	if (
		n &&
		!window.confirm(
			`${n} update${
				n > 1 ? "s are" : " is"
			} not sent yet. They stay on this phone and are sent when you sign in again. Sign out?`
		)
	)
		return;
	tr.logout();
}
const statusText = {
	"On the way": "On the way",
	Arrived: "On site",
	Done: "Done",
	"Could not do": "Could not do",
};
</script>

<template>
	<TechShell
		:title="dayLabel"
		:subtitle="
			state.route && dayLabel === 'Today'
				? `${fmtDay(state.route.date, {
						weekday: 'short',
						day: 'numeric',
						month: 'short',
				  })} · ${boot.fullname || ''}`
				: boot.fullname
		"
	>
		<template #actions>
			<Badge v-if="state.offline" theme="amber" variant="subtle" label="Offline" />
			<Badge
				v-if="state.pending"
				theme="blue"
				variant="subtle"
				:label="`${state.pending} to send`"
			/>
			<Button
				variant="ghost"
				size="lg"
				icon="lucide-log-out"
				aria-label="Sign out"
				title="Sign out"
				@click="logout"
			/>
		</template>

		<div v-if="state.failed.length" class="px-4 pt-4" role="alert">
			<div class="rounded-5 bg-surface-red-2 p-3 text-base text-ink-red-6">
				<div class="flex items-center gap-2">
					<span class="lucide-triangle-alert size-4 shrink-0" aria-hidden="true" />
					<span class="flex-1"
						>{{ state.failed.length }} update{{
							state.failed.length > 1 ? "s were" : " was"
						}}
						not accepted. Tell dispatch.</span
					>
					<Button
						variant="ghost"
						size="sm"
						:label="showFailed ? 'Hide' : 'Show'"
						:aria-expanded="showFailed"
						@click="showFailed = !showFailed"
					/>
				</div>
				<ul v-if="showFailed" class="mt-2 space-y-1.5">
					<li
						v-for="f in state.failed"
						:key="f.id"
						class="flex items-start gap-2 rounded-4 bg-surface-base px-3 py-2"
					>
						<span class="min-w-0 flex-1"
							><span class="block text-base text-ink-gray-8"
								>{{ f.label }} · {{ failedText(f) }}</span
							><span class="block text-sm text-ink-gray-5">{{ f.error }}</span></span
						>
						<Button
							variant="ghost"
							size="sm"
							label="Dismiss"
							:aria-label="`Dismiss the update for ${f.label}`"
							@click="tr.dismissFailed(f.id)"
						/>
					</li>
				</ul>
			</div>
		</div>

		<div v-if="state.route?.changed" class="px-4 pt-4" role="alert">
			<div
				class="flex items-center gap-2 rounded-5 bg-surface-amber-2 p-3 text-base text-ink-amber-7"
			>
				<span class="lucide-route size-4 shrink-0" aria-hidden="true" />
				<span class="flex-1">Dispatch sent you a new route. Check the stops.</span>
				<Button
					variant="solid"
					theme="gray"
					label="OK"
					aria-label="I have checked the new route"
					@click="tr.acknowledge"
				/>
			</div>
		</div>

		<div v-if="state.loading && !state.route" class="space-y-3 p-4" aria-busy="true">
			<div class="h-48 animate-pulse rounded-5 bg-surface-gray-2" />
			<div class="h-20 animate-pulse rounded-5 bg-surface-gray-2" />
			<div class="h-32 animate-pulse rounded-5 bg-surface-gray-2" />
		</div>
		<div
			v-else-if="!state.route"
			class="flex flex-col items-center gap-3 px-6 py-20 text-center"
		>
			<div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
				<span class="lucide-calendar-off size-6" aria-hidden="true" />
			</div>
			<p class="text-base-medium text-ink-gray-8">No route today</p>
			<p class="text-p-sm text-ink-gray-5">
				{{
					state.error ||
					"Your dispatcher has not published one yet. This page updates by itself."
				}}
			</p>
		</div>

		<template v-else>
			<div class="relative h-[32vh] min-h-[200px] border-b border-outline-gray-1">
				<div ref="el" class="absolute inset-0" />
			</div>

			<div class="px-4 pb-10 pt-4">
				<div class="rounded-5 bg-surface-elevation-1 p-4 shadow-sm">
					<div class="flex items-baseline justify-between gap-2">
						<span class="text-base-medium text-ink-gray-8"
							>{{ doneCount }} of {{ jobStops.length }} done</span
						>
						<span v-if="routeEnd" class="text-sm tabular-nums text-ink-gray-5"
							>Back by {{ fmtTime(routeEnd) }}</span
						>
					</div>
					<Progress :value="pct" size="md" class="mt-3" />
				</div>

				<section v-if="next" class="mt-5">
					<h2 class="text-sm text-ink-gray-5">
						{{ next.done_status === "Arrived" ? "You are here" : "Next stop" }}
					</h2>
					<router-link
						:to="`/tech/stop/${next.seq}`"
						class="mt-2 block rounded-5 border border-outline-gray-2 p-4 transition-transform active:scale-[0.99]"
					>
						<div class="flex items-start gap-3">
							<span
								class="grid size-7 shrink-0 place-items-center rounded-full text-sm font-semibold"
								:style="badge(next)"
								>{{ jobStops.indexOf(next) + 1 }}</span
							>
							<div class="min-w-0 flex-1">
								<div class="text-lg-semibold text-ink-gray-9">
									{{ label(next) }}
								</div>
								<div class="mt-1 text-sm text-ink-gray-5">
									{{ next.job?.address_text }}
								</div>
								<div class="mt-0.5 text-sm tabular-nums text-ink-gray-5">
									{{ fmtDuration(next.drive_min) }} drive ·
									{{ fmtDist(next.km) }}
									<template v-if="next.job?.window_from">
										· window {{ fmtTime(next.job.window_from) }}–{{
											fmtTime(next.job.window_to)
										}}</template
									>
								</div>
							</div>
							<span class="text-sm tabular-nums text-ink-gray-7">{{
								fmtTime(next.arrive)
							}}</span>
						</div>
					</router-link>
					<div class="mt-3 grid grid-cols-2 gap-2">
						<Dropdown :options="navOptions" class="w-full">
							<Button
								size="lg"
								variant="subtle"
								icon-left="lucide-navigation"
								label="Navigate"
								class="w-full"
							/>
						</Dropdown>
						<Button
							v-if="next.job?.contact_phone"
							size="lg"
							variant="subtle"
							icon-left="lucide-phone"
							label="Call"
							@click="call(next.job.contact_phone)"
						/>
						<Button
							v-else
							size="lg"
							variant="subtle"
							icon-left="lucide-info"
							label="Details"
							@click="$router.push(`/tech/stop/${next.seq}`)"
						/>
						<Button
							v-if="!['On the way', 'Arrived'].includes(next.done_status)"
							size="lg"
							variant="solid"
							theme="gray"
							icon-left="lucide-car"
							label="On my way"
							class="col-span-2"
							@click="tr.setStatus(next.seq, 'On the way')"
						/>
						<Button
							v-else-if="next.done_status === 'On the way'"
							size="lg"
							variant="solid"
							theme="gray"
							icon-left="lucide-map-pin-check"
							label="I have arrived"
							class="col-span-2"
							@click="tr.setStatus(next.seq, 'Arrived')"
						/>
						<Button
							v-else
							size="lg"
							variant="solid"
							theme="gray"
							icon-left="lucide-circle-check"
							label="Finish job"
							class="col-span-2"
							@click="$router.push(`/tech/stop/${next.seq}`)"
						/>
					</div>
				</section>
				<div v-else class="flex flex-col items-center gap-3 py-12 text-center">
					<div class="rounded-full bg-surface-green-2 p-3 text-ink-green-5">
						<span class="lucide-party-popper size-6" aria-hidden="true" />
					</div>
					<p class="text-base-medium text-ink-gray-8">All done for today</p>
					<p class="text-sm text-ink-gray-5">Thank you. Drive safely home.</p>
				</div>

				<section class="mt-6">
					<h2 class="text-sm text-ink-gray-5">Route</h2>
					<ol class="mt-1 divide-y divide-outline-gray-1" aria-label="All stops">
						<li v-for="(s, i) in jobStops" :key="s.seq">
							<router-link
								:to="`/tech/stop/${s.seq}`"
								class="flex min-h-14 items-center gap-3 py-2.5 active:bg-surface-gray-1"
							>
								<span
									class="grid size-6 shrink-0 place-items-center rounded-full text-xs font-semibold"
									:class="finished(s) && 'bg-surface-gray-2 text-ink-gray-5'"
									:style="badge(s)"
								>
									<span
										v-if="s.done_status === 'Done'"
										class="lucide-check size-3.5"
										aria-hidden="true"
									/>
									<span
										v-else-if="s.done_status === 'Could not do'"
										class="lucide-x size-3.5"
										aria-hidden="true"
									/>
									<template v-else>{{ i + 1 }}</template>
								</span>
								<span class="min-w-0 flex-1">
									<span
										class="block truncate text-base"
										:class="
											finished(s) ? 'text-ink-gray-5' : 'text-ink-gray-8'
										"
										>{{ label(s) }}</span
									>
									<span class="mt-0.5 block truncate text-sm text-ink-gray-5">{{
										s.job?.address_text
									}}</span>
								</span>
								<Badge
									v-if="s.done_status"
									:label="statusText[s.done_status]"
									:theme="statusTheme(statusText[s.done_status])"
									variant="subtle"
								/>
								<span v-else class="text-sm tabular-nums text-ink-gray-5">{{
									fmtTime(s.arrive)
								}}</span>
							</router-link>
						</li>
					</ol>
				</section>
			</div>
		</template>
	</TechShell>
</template>
