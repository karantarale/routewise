<script setup>
import { Button } from "frappe-ui";
import { useRouter } from "vue-router";

defineProps({ title: String, subtitle: String, back: String });
const router = useRouter();
</script>

<template>
	<div class="flex h-full flex-col bg-surface-base pb-[env(safe-area-inset-bottom)]">
		<header
			class="flex min-h-14 shrink-0 items-center gap-2 border-b border-outline-gray-1 px-2 pt-[env(safe-area-inset-top)]"
			:class="back ? '' : 'pl-4'"
		>
			<Button
				v-if="back"
				variant="ghost"
				size="lg"
				icon="lucide-chevron-left"
				aria-label="Back"
				@click="router.push(back)"
			/>
			<div class="min-w-0 flex-1 py-2">
				<h1 class="truncate text-lg-semibold text-ink-gray-9">{{ title }}</h1>
				<p v-if="subtitle" class="truncate text-xs text-ink-gray-5">{{ subtitle }}</p>
			</div>
			<slot name="actions" />
		</header>
		<div class="min-h-0 flex-1 overflow-y-auto overscroll-contain"><slot /></div>
		<slot name="footer" />
	</div>
</template>
