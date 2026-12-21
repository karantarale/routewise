// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { useColorScheme } from "frappe-ui";
import { computed } from "vue";

// frappe-ui owns light, dark and system (the "theme" key and <html data-theme>).
// Carry over the choice saved by earlier versions under "rw_theme", once.
try {
	const old = localStorage.getItem("rw_theme");
	if (old && !localStorage.getItem("theme")) localStorage.setItem("theme", old);
	localStorage.removeItem("rw_theme");
} catch (e) {
	/* storage can be blocked: the system setting applies */
}

export const scheme = useColorScheme();

// True when the page is painted dark, "system" resolved. The maps follow it.
export const dark = computed(() => scheme.resolvedColorScheme.value === "dark");
