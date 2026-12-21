<script setup>
import { PRIORITY_STYLE } from "@/lib/colors";
defineProps({ priority: String });
</script>

<template>
	<span v-if="priority" class="inline-flex items-center gap-1.5 text-sm text-ink-gray-7">
		<span
			class="size-3.5 shrink-0"
			:class="[PRIORITY_STYLE[priority]?.icon, PRIORITY_STYLE[priority]?.cls]"
			aria-hidden="true"
		/>
		{{ priority }}
	</span>
</template>
