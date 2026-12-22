# Jobs

## 1. Purpose

To define how to make Service Jobs, give them a map pin, and get them ready for planning.

## 2. Scope

Dispatchers and managers make jobs each day. Office staff can make them from Sales Orders.

## 3. Before You Start

- Skills and job types exist. See [Guided Setup](routewise-guided-setup.md), step 6.
- The setup is complete. Automatic pin lookups start only after the guided setup is complete.
- The customer address exists as an ERPNext Address.

## 4. Open the Page

- In Desk, open the **RouteWise** sidebar and click **Service Job**.
- On the RouteWise pages, click **Service jobs** in the sidebar. This page lists the jobs of one day. See section 5.8.
- On the Dispatch screen, a day with no jobs shows **Add a job**.

The Service Job form has three tabs:

| Tab | Contents |
|---|---|
| **Job** | Customer, job type, status, priority, address, contact, dates, time window, duration, description |
| **Needs** | **Required skills** and **Vehicle Type** |
| **Plan and result** | Shows after the first save. The plan, the technician, the planned and actual times, the technician notes, and the proof of service. |

📷 Screenshot placeholder: the Service Job form, tab Job.

## 5. Procedure

### 5.1 Make a Job by Hand

1. Open the Service Job list and click **Add Service Job**.
2. Optional: select the **Customer**.
3. Select the **Job Type**. It fills in the duration, the skills and the vehicle type.
4. Select the **Priority**: Low, Normal, High or Urgent. The default is Normal.
5. Select the **Address**. This field is required.
6. Optional: type the **Contact Phone** and the **Contact Email**.
7. Set the **Job Date**. This is the first day the job may be done.
8. Optional: set the **Due Date**. This is the last day the job should be done.
9. If the customer needs a visit at set hours, set **Window From** and **Window To**.
10. Check **Duration (min)**. The default is 60.
11. Optional: type the **Description**, and select the **Preferred Technician** and the **Depot**.
12. On the tab **Needs**, check **Required skills** and **Vehicle Type**.
13. Click **Save**.

### 5.2 Fields of a Job

| Field | Required | What it does |
|---|---|---|
| **Customer** | No | The customer. Visit updates use the customer email when **Contact Email** is empty. |
| **Job Type** | No | Fills in **Duration (min)**, **Required skills** and **Vehicle Type** when they are empty. |
| **Status** | Yes | Open by default. RouteWise sets it. See [Planning Rules](routewise-planning-rules.md). |
| **Priority** | Yes | Low, Normal, High or Urgent. A high priority makes the planner keep the job. |
| **Address** | Yes | Where the job is. The address needs a map pin. |
| **Contact Phone** | No | For the technician, and for text messages to the customer. |
| **Contact Email** | No | Visit updates go here. Empty: the customer email is used. |
| **Latitude**, **Longitude** | Read-only | Copied from the address pin. |
| **Job Date** | Yes | The first day the job may be done. |
| **Due Date** | No | The last day the job should be done. On the due date the job counts one priority level higher, and after it two levels. |
| **Window From**, **Window To** | No | The job must start between these times. Empty means any time. Set both or neither. |
| **Duration (min)** | Yes | Minutes of work at the site. Default 60. |
| **Description** | No | Shows in the technician app. |
| **Preferred Technician** | No | The planner gives the job to this person when the cost is small. |
| **Company** | No | The company. |
| **Depot** | No | The depot that does the job. Empty means the plan of any depot can take it. |
| **Required skills** | No | The technician must have every listed skill. |
| **Vehicle Type** | No | Only a technician with this vehicle type can do the job. |

On the tab **Plan and result**, RouteWise fills in **Route Plan**, **Technician**, **Planned Start**, **Planned End**, **Locked**, **Actual Start**, **Actual End**, **Technician notes**, **Signed By** and **Signature**. These fields are read-only.

### 5.3 Make Jobs from a Sales Order

1. Open a submitted Sales Order.
2. Click **RouteWise > Create Service Jobs**.
3. Read the message and confirm.
4. Read the result. It lists the jobs that RouteWise made and the lines that it skipped, with the reason.

RouteWise makes one job for each item line:

| Job field | Taken from |
|---|---|
| **Job Date** | The delivery date of the line. If the line has none, the delivery date of the order. |
| **Customer**, **Company** | The order |
| **Address** | The shipping address. If there is none, the customer address. |
| **Contact Phone** | The contact phone of the order, or the first contact mobile |
| **Description** | The item name, the quantity with its unit, and the order number |
| **Job Type** | **Default Job Type** in RouteWise Settings |
| **Depot** | **Default Depot** in RouteWise Settings |

A line is skipped for one of these reasons:

- A job already exists for this line.
- The Sales Order has no address.
- The line has no delivery date.

You can click the button again. RouteWise skips the lines that have a job. The Sales Order shows the number of its service jobs. Each item line stores its job in **Service Job**.

### 5.4 Import Jobs

1. Open the guided setup, step **Jobs**, and click **Open Data Import**. You can also open Data Import in Desk for the doctype Service Job.
2. Download the template.
3. Fill in one row for each job. Fill in at least **Address**, **Job Date** and **Duration (min)**.
4. Upload the file and start the import.

### 5.5 Get a Map Pin for an Address

The planner needs a map pin for each job. RouteWise adds the section **Map pin (RouteWise)** to the Address form, with **Latitude**, **Longitude**, **Pin status** and **Pin note**.

| **Pin status** | Meaning |
|---|---|
| Not set | No pin yet. RouteWise looks it up. |
| Found | An address search found the pin. |
| Manual | A person set the pin. RouteWise never changes it. |
| Not found | The search services answered, but found no match. Set the pin by hand. |

RouteWise keeps the pins correct in these ways:

- When a job is saved and its address has no pin, RouteWise looks it up in the background.
- When an address line changes on an address that RouteWise uses, RouteWise clears the pin and looks it up again. A Manual pin stays.
- Every 10 minutes, RouteWise looks up the missing pins of open jobs, 20 at a time.
- When no search service answers, the status stays **Not set**. The next scheduled run tries again.

To look up a pin now, do these steps:

1. Open the Address.
2. Click **RouteWise > Find pin automatically**.
3. Read the message: **Pin found**, or **No match. Set the pin on the map.**

### 5.6 Set a Pin on the Map

1. Open the Address, Depot, Technician or Service Job in Desk.
2. Click **RouteWise > Set map pin**. The pin page `/routewise/pin` opens in a new tab.
3. Optional: type in **Search to jump to a place** and select a result.
4. Click the map to place the pin.
5. Drag the pin to the exact place.
6. Click **Save pin**.
7. Close the tab and go back to the form. The form reloads.

A pin that you set on the pin page has the status Manual. RouteWise copies the pin of an address to the open jobs at that address that have no pin. For a Service Job, the pin page sets the pin of its address. For a Technician, it sets the home pin.

📷 Screenshot placeholder: the pin page with a pin and the Save pin button.

### 5.7 Other Buttons on the Job

| Button | What it does |
|---|---|
| **RouteWise > Show on map** | Opens Dispatch on the job date and the depot, with the job open. |
| **RouteWise > Set map pin** | Opens the pin page for the address of the job. |

### 5.8 See the Jobs of a Day

1. Click **Service jobs** in the RouteWise sidebar, or open `/routewise/jobs`.
2. Use the arrows next to the date to go to the previous or next day. Click the date to go to today.
3. If the site has more than one depot, select the depot, or **All depots**.

The page opens on the day and the depot that Dispatch shows. The list shows the customer, the job number, the job type, the duration, the address, the technician, the arrival time, the priority and the status. The arrival time is red when the technician runs late.

The status of a job is one of these:

| Status | Meaning |
|---|---|
| **Not planned** | The job is on no route. |
| **Planned** | The job is on a route that is not published. |
| **Scheduled** | The job is on a published route. |
| **On the way**, **On site** | The technician reported it in the app. |
| **Done**, **Could not do** | The technician finished the job. |

To find jobs:

| Control | What it does |
|---|---|
| **All**, **Not planned**, **Open** | Shows all jobs, the jobs without a route, or the jobs that are not finished. Each tab shows the count. |
| **Search jobs** | Finds a customer, a job number, a job type or an address. |
| **Priority** | Shows one priority only. |
| **Technician** | Shows the jobs of one technician only. |
| **Clear filters** | Removes the search and the filters. |

Click **New job** to make a job for the day in Desk. Click **Dispatch** to open the day on the Dispatch screen.

📷 Screenshot placeholder: the Service jobs page with the list of the day.

### 5.9 Open a Job

1. On the **Service jobs** page, click a job. The job page opens.
2. Use the up and down arrows in the header to go to the previous or next job of the day.

The right side shows the customer, the address, **Schedule** and **Job**. On a phone, it shows first.

| Item | What it does |
|---|---|
| **Call** | Calls the contact phone. |
| **Map** | Opens the place in Google Maps in a new tab. |
| Link button | Copies the link of the customer tracking page. |
| **Technician** | Moves the job to another technician, or gives a technician to a job without a route. Click **Remove from plan** to take the job off its route. |
| **Lock**, **Unlock** | Keeps the job with its technician and in its order when you click **Re-plan**. |
| **From** | Opens the Sales Order that made the job. |

The **Technician** menu and **Lock** show only when the day has a plan that is not planning now. A change follows the same rules as a change on the Dispatch screen. See [Dispatch](routewise-dispatch.md), section 5.6.

The **Activity** tab shows these items:

1. The progress of the job: Scheduled, On the way, On site, Done.
2. The stop before and after the job on the route of the technician. Click a stop to open its job.
3. **What to do**: the description of the job.
4. **Technician's notes**: the notes from the app.
5. The history: who made the job, the comments, and each change of status, technician or date.
6. **Add a comment**. Type the comment and click **Comment**. The comment also shows on the Service Job form in Desk.

The **Proof** tab shows how many photos and signatures the technician added. Click **See them in Desk** to open them.

Click **More actions** (the three dots) in the header for **Show on Dispatch**, **Open in Desk**, **Open (Sales Order)** and **Copy tracking link**.

📷 Screenshot placeholder: the job page with the Activity tab and the Schedule.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| The address has no map pin, so this job cannot be planned yet. | Set the pin. See section 5.6. |
| This address has no map pin. Jobs here cannot be planned. | The address status is Not set or Not found. Click **RouteWise > Find pin automatically**, or set the pin on the map. |
| Set both window times, or neither. | Only one window time is set. Set both, or clear both. |
| The time window must end after it starts. | **Window To** is before **Window From**. Correct the times. |
| Duration must be more than zero. | Set **Duration (min)** to 1 or more. |
| Submit the Sales Order first. | **Create Service Jobs** works on a submitted Sales Order only. |
| Pins can be set on Address, Depot and Technician only. | The pin page was opened for another doctype. Open it from one of these forms. |
| That is not a valid position. | The latitude or longitude is out of range. Place the pin again. |
| No pins are found | The setup is not complete, or the scheduler is off. Complete the guided setup and turn the scheduler on. |

## 7. Important Notes

- A job with no pin is not planned. Its reason is **No map pin**.
- RouteWise never sends other ERPNext addresses, such as a billing address, to a search service.
- When a job is cancelled, it leaves its plan. Its stop goes away from each route that is not published. A published route keeps the stop until the next Re-plan.
- A job that is Done, Could not do or Cancelled is never planned again.
