<script setup>
import { Button } from "frappe-ui";
import { inject } from "vue";

defineProps({
	title: String,
	intro: String,
	nextLabel: { type: String, default: "Next" },
	nextDisabled: Boolean,
	busy: Boolean,
	hideBack: Boolean,
	hideNext: Boolean,
});
const emit = defineEmits(["next"]);
const nav = inject("nav");
</script>

<template>
	<div class="min-w-0">
		<h1 class="text-xl-semibold text-ink-gray-9">{{ title }}</h1>
		<p v-if="intro" class="mt-1.5 text-p-base text-ink-gray-6">{{ intro }}</p>
		<div class="mt-6 space-y-5"><slot /></div>
		<div class="mt-8 flex items-center justify-between border-t border-outline-gray-1 pt-4">
			<Button
				v-if="!hideBack && nav.index.value > 0"
				variant="ghost"
				icon-left="lucide-arrow-left"
				label="Back"
				@click="nav.back()"
			/>
			<span v-else />
			<div class="flex gap-2">
				<slot name="actions" />
				<Button
					v-if="!hideNext"
					variant="solid"
					theme="gray"
					:label="nextLabel"
					icon-right="lucide-arrow-right"
					:loading="busy"
					:disabled="nextDisabled"
					@click="emit('next')"
				/>
			</div>
		</div>
	</div>
</template>
