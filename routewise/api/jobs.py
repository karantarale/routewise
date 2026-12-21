# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Read data for the Service jobs, Job and Technicians pages. Changes go through api.edit, like on the board."""

import frappe
from frappe.utils import time_diff_in_seconds

from routewise import proof
from routewise.api.board import _group
from routewise.planning.units import to_sec

JOB_FIELDS = (
	"name",
	"customer",
	"job_type",
	"priority",
	"status",
	"duration_min",
	"window_from",
	"window_to",
	"address",
	"contact_phone",
	"technician",
	"locked",
	"depot",
	"job_date",
)
# What the screens call a job: the technician's live status comes first, then the job's own status
LIVE = {"Arrived": "On site", "In progress": "On site"}
CLOSED = ("On the way", "In progress", "Done", "Could not do", "Cancelled")


@frappe.whitelist(methods=["GET"])
def list_jobs(date: str, depot: str | None = None):
	"""The day's jobs with their technician, arrival time and status, plus the plan for the day."""
	frappe.has_permission("Service Job", "read", throw=True)
	rows = frappe.get_all(
		"Service Job",
		{"job_date": date, "status": ["!=", "Cancelled"]},
		list(JOB_FIELDS),
		order_by="name",
	)
	if depot:
		rows = [r for r in rows if r.depot in (depot, None, "")]
	plan = _plan_for(date, depot)
	stops = _stops_for(plan, [r.name for r in rows])
	_decorate(rows, stops)
	return {"jobs": rows, "plan": plan, "technicians": _technicians(depot)}


@frappe.whitelist(methods=["GET"])
def get_job(name: str):
	"""One job with its place on a route, the stops either side, proof and history."""
	frappe.has_permission("Service Job", "read", name, throw=True)
	job = frappe.get_doc("Service Job", name)
	row = frappe._dict({f: job.get(f) for f in JOB_FIELDS})
	row.update(
		description=job.description,
		notes=job.notes,
		skills=[s.skill for s in job.skills],
		source_doctype=job.source_doctype,
		source_name=job.source_name,
		contact_email=job.contact_email,
		lat=job.latitude,
		lng=job.longitude,
		signed_by=job.signed_by,
		actual_start=job.actual_start,
		actual_end=job.actual_end,
	)
	plan = _plan_for(str(job.job_date), job.depot) if job.job_date else None
	stops = _stops_for(plan, [name])
	_decorate([row], stops)
	stop = stops.get(name)
	return {
		"job": row,
		"plan": plan,
		"route": _route_around(stop) if stop else None,
		"proof": proof.counts([name]).get(name, {"photos": 0, "signed": False}),
		"activity": _activity(job),
		"siblings": _siblings(job),
	}


@frappe.whitelist(methods=["GET"])
def list_technicians(date: str, depot: str | None = None):
	"""Every technician with skills, hours and how full the day is."""
	frappe.has_permission("Technician", "read", throw=True)
	filters = {"depot": depot} if depot else {}
	rows = frappe.get_all(
		"Technician",
		filters,
		[
			"name",
			"technician_name",
			"active",
			"color",
			"depot",
			"user",
			"vehicle_type",
			"custom_hours",
			"work_start",
			"work_end",
			"break_minutes",
		],
		order_by="active desc, technician_name",
	)
	skills = _group("Technician Skill", "parent", [r.name for r in rows], "skill")
	routes = {
		r.technician: r
		for r in frappe.get_all(
			"Technician Route",
			{"plan_date": date, "technician": ["in", [r.name for r in rows] or [""]]},
			[
				"technician",
				"job_count",
				"overtime_min",
				"drive_min",
				"work_min",
				"start_time",
				"end_time",
				"status",
			],
		)
	}
	settings = frappe.get_cached_doc("RouteWise Settings")
	for r in rows:
		r.skills = skills.get(r.name, [])
		hours = r if r.custom_hours else settings
		r.work_start, r.work_end = str(hours.work_start or ""), str(hours.work_end or "")
		r.route = _day(routes.get(r.name), hours)
	return rows


def _plan_for(date, depot):
	"""The day's Route Plan for the depot as {name, revision, status}, or None."""
	if not depot:
		return None
	return frappe.db.get_value(
		"Route Plan", {"plan_date": date, "depot": depot}, ["name", "revision", "status"], as_dict=True
	)


def _stops_for(plan, jobs):
	"""{job: stop} for the jobs on the plan's routes, with the route's technician and colour."""
	if not plan or not jobs:
		return {}
	routes = {
		r.name: r
		for r in frappe.get_all(
			"Technician Route", {"route_plan": plan.name}, ["name", "technician", "color", "status"]
		)
	}
	rows = frappe.get_all(
		"Technician Route Stop",
		{
			"parenttype": "Technician Route",
			"parent": ["in", list(routes) or [""]],
			"service_job": ["in", jobs],
		},
		["parent", "seq", "service_job", "arrive", "finish", "done_status", "late_min", "locked"],
	)
	out = {}
	for s in rows:
		route = routes[s.parent]
		s.update(
			route=s.parent,
			technician=route.technician,
			color=route.color,
			published=route.status != "Planned",
		)
		out[s.service_job] = s
	return out


def _decorate(rows, stops):
	"""Add customer and technician names, address, arrival and the status the screens show."""
	customers = _names("Customer", "customer_name", [r.customer for r in rows])
	techs = _names(
		"Technician", "technician_name", [r.technician for r in rows] + [s.technician for s in stops.values()]
	)
	addresses = _addresses([r.address for r in rows])
	for r in rows:
		stop = stops.get(r.name)
		r.technician = stop.technician if stop else r.technician
		r.customer_name = customers.get(r.customer, "")
		r.technician_name = techs.get(r.technician, "")
		r.address_text = addresses.get(r.address, "")
		r.window_from, r.window_to = str(r.window_from or ""), str(r.window_to or "")
		r.arrive = str(stop.arrive) if stop and stop.arrive is not None else ""
		r.finish = str(stop.finish) if stop and stop.finish is not None else ""
		r.seq = stop.seq if stop else None
		r.color = stop.color if stop else None
		r.late_min = stop.late_min if stop else 0
		r.live = _status(r, stop)


def _status(job, stop):
	if stop and stop.done_status:
		return LIVE.get(stop.done_status, stop.done_status)
	if job.status in CLOSED:
		return LIVE.get(job.status, job.status)
	if stop:
		return "Scheduled" if stop.published else "Planned"
	return "Scheduled" if job.technician else "Not planned"


def _route_around(stop):
	"""The stop before and after this one on the same route."""
	rows = frappe.get_all(
		"Technician Route Stop",
		{"parenttype": "Technician Route", "parent": stop.route, "stop_type": "Job"},
		["seq", "service_job", "arrive", "leg_drive_min", "done_status"],
		order_by="seq",
	)
	at = next(i for i, r in enumerate(rows) if r.service_job == stop.service_job)
	near = rows[max(0, at - 1) : at + 2]
	jobs = {
		j.name: j.customer
		for j in frappe.get_all(
			"Service Job", {"name": ["in", [r.service_job for r in near]]}, ["name", "customer"]
		)
	}
	customers = _names("Customer", "customer_name", list(jobs.values()))
	for r in near:
		r.number = rows.index(r) + 1
		r.customer_name = customers.get(jobs.get(r.service_job), "") or r.service_job
		r.arrive = str(r.arrive or "")
	return {
		"name": stop.route,
		"technician": stop.technician,
		"technician_name": frappe.db.get_value("Technician", stop.technician, "technician_name"),
		"color": stop.color,
		"published": stop.published,
		"number": at + 1,
		"count": len(rows),
		"stops": near,
	}


def _activity(job):
	"""Comments and the changes that matter to a dispatcher, newest last."""
	out = [{"kind": "created", "by": job.owner, "at": job.creation, "text": _source_text(job)}]
	for c in frappe.get_all(
		"Comment",
		{"reference_doctype": "Service Job", "reference_name": job.name, "comment_type": "Comment"},
		["owner", "creation", "content"],
	):
		out.append({"kind": "comment", "by": c.owner, "at": c.creation, "text": c.content})
	for v in frappe.get_all(
		"Version", {"ref_doctype": "Service Job", "docname": job.name}, ["owner", "creation", "data"]
	):
		for field, old, new in (frappe.parse_json(v.data) or {}).get("changed", []):
			if field in ("status", "technician", "job_date") and new:
				out.append({"kind": field, "by": v.owner, "at": v.creation, "text": str(new), "from": old})
	out.sort(key=lambda e: e["at"])
	names = _names("User", "full_name", [e["by"] for e in out])
	for e in out:
		e["by_name"] = names.get(e["by"], e["by"])
		e["at"] = str(e["at"])
	return out


def _source_text(job):
	return f"made this job from {job.source_name}" if job.source_name else "made this job"


def _siblings(job):
	"""The job before and after this one in the same day's list, for the up and down buttons."""
	names = frappe.get_all(
		"Service Job",
		{"job_date": job.job_date, "status": ["!=", "Cancelled"]},
		pluck="name",
		order_by="name",
	)
	i = names.index(job.name) if job.name in names else -1
	return {
		"prev": names[i - 1] if i > 0 else None,
		"next": names[i + 1] if 0 <= i < len(names) - 1 else None,
	}


def _technicians(depot):
	filters = {"active": 1, **({"depot": depot} if depot else {})}
	return frappe.get_all(
		"Technician", filters, ["name", "technician_name", "color"], order_by="technician_name"
	)


def _day(route, hours):
	"""How full the technician's day is: 1.0 is the whole shift."""
	if not route:
		return None
	shift = (to_sec(hours.work_end, 17 * 3600) - to_sec(hours.work_start, 8 * 3600)) - (
		hours.break_minutes or 0
	) * 60
	used = (
		time_diff_in_seconds(str(route.end_time), str(route.start_time))
		if route.start_time and route.end_time
		else 0
	)
	return {
		"status": route.status,
		"jobs": route.job_count,
		"overtime_min": route.overtime_min,
		"drive_min": route.drive_min,
		"start_time": str(route.start_time or ""),
		"end_time": str(route.end_time or ""),
		"load": round(used / shift, 3) if shift > 0 else 0,
	}


def _names(doctype, field, names):
	names = {n for n in names if n}
	if not names:
		return {}
	return dict(frappe.get_all(doctype, {"name": ["in", list(names)]}, ["name", field], as_list=True))


def _addresses(names):
	names = {n for n in names if n}
	if not names:
		return {}
	return {
		a.name: ", ".join(x for x in (a.address_line1, a.city, a.pincode) if x)
		for a in frappe.get_all(
			"Address", {"name": ["in", list(names)]}, ["name", "address_line1", "city", "pincode"]
		)
	}
