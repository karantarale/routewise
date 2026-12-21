// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// The day and depot the staff list pages show: from the link, else the day open on Dispatch.
import { usePlan } from "@/stores/plan";

export function dayOf(query) {
	const { state } = usePlan();
	return {
		date: query.date || state.date,
		depot: query.depot ?? (state.depot || window.default_depot || ""),
	};
}
