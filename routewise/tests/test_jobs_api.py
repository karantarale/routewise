# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

import frappe

from routewise.api import jobs
from routewise.tests.test_plan_flow import DAY, PlanFlowCase


class TestListJobs(PlanFlowCase):
	def listed(self):
		return {j.name: j for j in jobs.list_jobs(DAY, "Test Depot")["jobs"]}

	def test_without_a_plan_every_job_is_not_planned(self):
		listed = self.listed()
		self.assertEqual(set(listed), set(self.jobs))
		self.assertEqual({j.live for j in listed.values()}, {"Not planned"})

	def test_a_planned_job_has_its_technician_and_arrival(self):
		plan = self.run_plan(self.new_plan())
		ann = self.job_ids_of(plan, "Test Ann")[0]
		job = self.listed()[ann]
		self.assertEqual((job.technician, job.live), ("Test Ann", "Planned"))
		self.assertTrue(job.arrive and job.seq)

	def test_publish_turns_planned_into_scheduled(self):
		plan = self.run_plan(self.new_plan())
		plan.publish()
		self.assertEqual({j.live for j in self.listed().values()}, {"Scheduled"})

	def test_the_technician_s_live_status_wins(self):
		plan = self.run_plan(self.new_plan())
		plan.publish()
		job = self.job_ids_of(plan, "Test Ann")[0]
		route = frappe.get_doc("Technician Route", self.route_of(plan, "Test Ann")[0])
		next(s for s in route.stops if s.service_job == job).db_set("done_status", "Arrived")
		self.assertEqual(self.listed()[job].live, "On site")

	def test_cancelled_jobs_are_left_out(self):
		frappe.db.set_value("Service Job", self.jobs[0], "status", "Cancelled")
		self.assertNotIn(self.jobs[0], self.listed())

	def test_needs_read_permission(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		with self.assertRaises(frappe.PermissionError):
			jobs.list_jobs(DAY, "Test Depot")


class TestGetJob(PlanFlowCase):
	def test_shows_the_stops_either_side_on_the_route(self):
		plan = self.run_plan(self.new_plan())
		on_route = self.job_ids_of(plan, "Test Ann")
		data = jobs.get_job(on_route[0])
		self.assertEqual(data["route"]["technician"], "Test Ann")
		self.assertEqual(data["route"]["number"], 1)
		self.assertEqual([s.service_job for s in data["route"]["stops"]], on_route[:2])
		self.assertEqual(data["plan"].name, plan.name)

	def test_a_job_without_a_route_has_no_route(self):
		data = jobs.get_job(self.jobs[0])
		self.assertIsNone(data["route"])
		self.assertEqual(data["job"].live, "Not planned")

	def test_history_lists_comments_and_status_changes(self):
		job = frappe.get_doc("Service Job", self.jobs[0])
		job.add_comment("Comment", "Gate code 4411")
		changes = {"changed": [["status", "Open", "Could not do"], ["description", "a", "b"]]}
		frappe.get_doc(
			{
				"doctype": "Version",
				"ref_doctype": "Service Job",
				"docname": job.name,
				"data": frappe.as_json(changes),
			}
		).insert(ignore_permissions=True)
		kinds = [(e["kind"], e["text"]) for e in jobs.get_job(job.name)["activity"]]
		self.assertEqual(kinds[0][0], "created")
		self.assertIn(("comment", "Gate code 4411"), kinds)
		self.assertIn(("status", "Could not do"), kinds)
		self.assertNotIn("description", [k for k, _ in kinds], "only changes a dispatcher needs are listed")

	def test_siblings_follow_the_day_list(self):
		ordered = sorted(self.jobs)
		self.assertEqual(jobs.get_job(ordered[1])["siblings"], {"prev": ordered[0], "next": ordered[2]})
		self.assertIsNone(jobs.get_job(ordered[0])["siblings"]["prev"])


class TestListTechnicians(PlanFlowCase):
	def test_lists_skills_and_the_day_s_load(self):
		plan = self.run_plan(self.new_plan())
		rows = {t.name: t for t in jobs.list_technicians(DAY, "Test Depot")}
		self.assertEqual(rows["Test Ann"].skills, ["Test gas", "Test roof"])
		day = rows["Test Ann"].route
		self.assertEqual(day["jobs"], len(self.job_ids_of(plan, "Test Ann")))
		self.assertGreater(day["load"], 0)

	def test_a_technician_without_a_route_has_no_day(self):
		rows = {t.name: t for t in jobs.list_technicians(DAY, "Test Depot")}
		self.assertIsNone(rows["Test Bob"].route)
		self.assertTrue(rows["Test Bob"].work_start)
