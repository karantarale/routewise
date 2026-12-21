<script setup>
defineProps({ label: String, hint: String, for: String });
</script>

<template>
	<div class="space-y-1.5">
		<label :for="$props.for" class="block text-xs text-ink-gray-5">{{ label }}</label>
		<slot />
		<p v-if="hint" class="text-p-xs text-ink-gray-5">{{ hint }}</p>
	</div>
</template>
