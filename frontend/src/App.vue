<script setup>
import { useMediaQuery } from "@vueuse/core";
import {
	Avatar,
	DesktopShell,
	Dropdown,
	FrappeUIProvider,
	MobileNav,
	MobileNavItem,
	MobileShell,
	ScrollArea,
	Sidebar,
	SidebarHeader,
	SidebarItem,
	SidebarLabel,
} from "frappe-ui";
import { computed, h } from "vue";
import { useRoute, useRouter } from "vue-router";
import { boot } from "./lib/boot";
import { scheme } from "./lib/theme";

const route = useRoute();
const router = useRouter();
const wide = useMediaQuery("(min-width: 768px)");
const isTech = computed(() => route.path === "/tech" || route.path.startsWith("/tech/"));
const shell = computed(() => boot.isStaff && !isTech.value);

const places = [
	{ label: "Dispatch", icon: "lucide-route", route: "/dispatch" },
	{ label: "Service jobs", short: "Jobs", icon: "lucide-wrench", route: "/jobs" },
	{ label: "Technicians", icon: "lucide-users", route: "/technicians" },
	{ label: "Insights", icon: "lucide-chart-column", route: "/insights" },
];
const isActive = (p) => route.path.startsWith(p);

const THEMES = [
	{ label: "Light", value: "light", icon: "lucide-sun" },
	{ label: "Dark", value: "dark", icon: "lucide-moon" },
	{ label: "System", value: "system", icon: "lucide-monitor" },
];
const check = ({ selected }) =>
	selected ? h("span", { class: "lucide-check size-4 shrink-0 text-ink-gray-7" }) : null;

const menu = computed(() => [
	...(boot.isManager
		? [
				{
					label: "Guided setup",
					icon: "lucide-list-checks",
					onClick: () => router.push("/setup"),
				},
				{
					label: "RouteWise settings",
					icon: "lucide-settings",
					onClick: () => (window.location.href = "/desk/routewise-settings"),
				},
		  ]
		: []),
	{
		label: "Open Desk",
		icon: "lucide-app-window",
		onClick: () => (window.location.href = "/desk/routewise"),
	},
	{
		label: "Theme",
		icon: "lucide-sun-moon",
		submenu: THEMES.map((t) => ({
			label: t.label,
			icon: t.icon,
			selected: scheme.colorScheme.value === t.value,
			slots: { suffix: check },
			onClick: () => scheme.setColorScheme(t.value),
		})),
	},
	{
		label: "Log out",
		icon: "lucide-log-out",
		onClick: () => (window.location.href = "/api/method/web_logout"),
	},
]);
</script>

<template>
	<FrappeUIProvider>
		<!-- Technician app: a phone screen. On a computer it sits in a phone-sized frame. -->
		<div
			v-if="!shell"
			class="flex h-dvh w-full justify-center bg-surface-gray-2 text-ink-gray-9 md:items-center"
		>
			<div
				class="relative h-full w-full overflow-hidden bg-surface-base"
				:class="
					isTech &&
					'max-w-[420px] md:h-[844px] md:max-h-[calc(100dvh-3rem)] md:rounded-6 md:shadow-xl'
				"
			>
				<router-view />
			</div>
		</div>

		<div v-else-if="wide" class="h-dvh w-full bg-surface-base text-ink-gray-9">
			<DesktopShell :scroll="false">
				<template #sidebar>
					<Sidebar width="14rem" class="border-r">
						<SidebarHeader
							title="RouteWise"
							:subtitle="boot.defaultDepot || 'Field service'"
							:menu-items="menu"
						/>
						<ScrollArea class="min-h-0 flex-1" viewport-class="px-2 pt-0.5 pb-10">
							<div class="space-y-0.5">
								<SidebarItem
									v-for="p in places"
									:key="p.route"
									:label="p.label"
									:icon="p.icon"
									:route="p.route"
									:active="isActive(p.route)"
								/>
							</div>
							<template v-if="boot.isTechnician">
								<div class="mt-4 flex h-7 items-center">
									<SidebarLabel>Field</SidebarLabel>
								</div>
								<div class="mt-0.5 space-y-0.5">
									<SidebarItem
										label="Technician app"
										icon="lucide-smartphone"
										route="/tech"
									/>
								</div>
							</template>
						</ScrollArea>
						<div class="border-t border-outline-gray-1 p-2">
							<SidebarItem :label="boot.fullname || boot.user">
								<template #prefix>
									<Avatar :label="boot.fullname || boot.user" size="xs" />
								</template>
							</SidebarItem>
						</div>
					</Sidebar>
				</template>
				<router-view />
			</DesktopShell>
		</div>

		<div v-else class="h-dvh w-full bg-surface-base text-ink-gray-9">
			<MobileShell>
				<router-view />
				<template #nav>
					<MobileNav>
						<MobileNavItem
							v-for="p in places"
							:key="p.route"
							:label="p.short || p.label"
							:icon="p.icon"
							:active="isActive(p.route)"
							@click="router.push(p.route)"
						/>
						<Dropdown :options="menu" side="top" align="end">
							<MobileNavItem label="More" icon="lucide-menu" :active="false" />
						</Dropdown>
					</MobileNav>
				</template>
			</MobileShell>
		</div>
	</FrappeUIProvider>
</template>
