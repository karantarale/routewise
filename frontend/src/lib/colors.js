// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

// Colour-blind-safe palette, readable on light and dark maps.
export const PALETTE = [
	"#0072B2",
	"#E69F00",
	"#009E73",
	"#D55E00",
	"#CC79A7",
	"#56B4E9",
	"#8E6C8A",
	"#278050",
	"#B8860B",
	"#C0392B",
	"#5D6D7E",
	"#1ABC9C",
];

// Black or white text, whichever reads better on this background colour (WCAG relative luminance)
export function textOn(hex) {
	const [r, g, b] = [1, 3, 5].map((i) => {
		const c = parseInt(hex.slice(i, i + 2), 16) / 255;
		return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
	});
	const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
	const onBlack = (L + 0.05) / 0.0556; // contrast of #111111 on this colour
	const onWhite = 1.05 / (L + 0.05);
	return onBlack > onWhite ? "#111111" : "#ffffff";
}

export const colorFor = (index, own) => own || PALETTE[index % PALETTE.length];

// Priority: an icon in the colour of its weight, beside the word in gray.
export const PRIORITY_STYLE = {
	Low: { label: "Low", cls: "text-ink-gray-4", icon: "lucide-chevron-down" },
	Normal: { label: "Normal", cls: "text-ink-gray-5", icon: "lucide-equal" },
	High: { label: "High", cls: "text-ink-amber-6", icon: "lucide-chevrons-up" },
	Urgent: { label: "Urgent", cls: "text-ink-red-5", icon: "lucide-circle-alert" },
};

// Plain words for reason codes, shown in the Not planned panel.
export const REASONS = {
	NO_PIN: "No map pin",
	ALREADY_STARTED: "Started with someone not on this plan",
	NO_SKILL: "No technician has the skill",
	NO_VEHICLE: "No matching vehicle",
	NO_ROAD: "No road to this job",
	OUTSIDE_HOURS: "Outside working hours",
	DOES_NOT_FIT: "Does not fit",
	DOES_NOT_FIT_HORIZON: "No room before the due date",
	NOBODY_WORKING: "Nobody works on its days",
	NOT_WORTH_IT: "Fits, but costs extra driving",
	UNASSIGNED: "Removed from the plan",
	NEW: "Not planned yet",
};

export const REASON_ICON = {
	NO_PIN: "lucide-map-pin-off",
	ALREADY_STARTED: "lucide-user-check",
	NO_SKILL: "lucide-graduation-cap",
	NO_VEHICLE: "lucide-truck",
	NO_ROAD: "lucide-route-off",
	OUTSIDE_HOURS: "lucide-clock-alert",
	DOES_NOT_FIT: "lucide-hourglass",
	DOES_NOT_FIT_HORIZON: "lucide-calendar-x",
	NOBODY_WORKING: "lucide-calendar-off",
	NOT_WORTH_IT: "lucide-fuel",
	UNASSIGNED: "lucide-circle-minus",
	NEW: "lucide-inbox",
};

// Live status of a stop, as a Badge theme.
export const statusTheme = (s) =>
	({
		Done: "green",
		"On the way": "blue",
		Arrived: "blue",
		"On site": "blue",
		"Could not do": "red",
		"Not planned": "amber",
	}[s] || "gray");
