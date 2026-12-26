# RouteMates Phase 1: Research and Product Understanding

Dec 25, 2026 · @Luqman Butt

> **First version:** this page describes the version without accounts, up to commit `2d23772`. The present application has three portals and
> bookings. See [the architecture](../architecture-update.md).

## What this phase covers

### Objective

Before writing any code, you must understand how carpooling products work, study existing ones, identify their key features, and understand the real problem that RouteMates solves for UET Lahore students.

The purpose of this phase is to help you think beyond coding. You should understand the product, its users, its value to students, and why each data structure and algorithm in the approved proposal is needed.

RouteMates is a website that helps UET students find carpool partners whose road route to campus fits their own. It ranks passengers by **detour**: the extra road distance a driver covers to pick someone up.

RouteMates finds and ranks **candidates**. It does not book a ride. Keep this difference clear in the report and the demonstration:

| In this project | Future work, not built |
| --- | --- |
| Driver and rider records | Matching by travel day and departure time |
| Matching by road distance, with R and L | A passenger accepting or refusing a ride |
| Ranked passengers and the pickup route on a map | Reserving a seat |
| Request queue and undo | Messages between driver and passenger |
| Six matching variants and their benchmark | Login, user verification, live tracking and payments |

A match therefore means “this pickup fits your R and L”. It does not mean that the passenger travels at the same time or has agreed. The seats value is only used to stop a driver whose car is full.

## 1. Research Existing Products

Explore the following existing carpooling platforms:

1. **BlaBlaCar** (long-distance carpooling): [website](https://www.blablacar.com/), [engineering article on how it matches people](https://medium.com/blablacar/how-blablacar-matches-passengers-and-drivers-with-machine-learning-1cf151451f)
2. **Quick Ride** (daily office carpooling, India): [ride takers page](https://quickride.in/ride-takers.php), [App Store page](https://apps.apple.com/in/app/quick-ride/id1071794769)
3. **Liftshare** (UK, with private university schemes): [how it works](https://liftshare.com/uk/about/howto), [University of Edinburgh scheme](https://transport.ed.ac.uk/driving/liftshare)
4. **DriveLu** (Pakistan): [App Store page](https://apps.apple.com/pk/app/drivelu/id1627883118)
5. **razacar** (Karachi, with university pilots): [website](https://razacar.com), [App Store page](https://apps.apple.com/app/id6670546569)

Also study the method most students use now: WhatsApp and Facebook groups. This [Express Tribune article](https://tribune.com.pk/story/2570794/carpooling-via-whatsapp-gains-traction) describes how WhatsApp carpooling works in Islamabad.

For each platform, explore its website, product features, screens, user roles and overall functionality.

Pay attention to:

- What features does the platform provide?
- What problem does it solve for people who travel the same way?
- What type of trip does it target: daily commute, university, or long distance?
- Who are its primary users?
- What do its search, results and map screens look like?
- How does a driver post a trip, and how does a passenger ask to join?
- How does it decide that two people match: same area, same route, or same time?
- Does it consider the driver’s detour? Does it show the detour to the driver?
- How does it order the results?
- How does it handle seats, and what happens when a car is full?
- How does it verify users and keep them safe?
- How does it share the cost of the trip?
- Is it available in Lahore?
- What makes the platform different from its competitors?

Do not simply copy the features or designs of existing products. Understand their approaches, identify useful ideas and think about how RouteMates can do one thing better: match by real road detour.

## 2. Understand Our Product

After researching the existing platforms, answer the following questions about RouteMates.

### A. Who Is It For, and Who Pays?

RouteMates is a course project, so nobody buys it and there are no subscription plans. Identify who benefits from it and who has to accept it.

Consider:

- UET students who drive to campus and have empty seats.
- UET students who need a ride.
- Ma’am, who approved the proposal and will evaluate the final project.
- UET itself, which could run such a service if the project ever grew.

Explain why a student would use it, and what would make them stop using it. Also explain how it stays free to run, since it will be deployed on free resources. Fuel cost is something students settle between themselves; RouteMates does not handle payments.

### B. Who Uses It Every Day?

Identify the different people who will interact with the system. The proposal does not define separate roles, so use this list as a starting point and settle it in your report:

- **Driver:** Enters home location and seats, sets the search radius (R) and detour limit (L), requests a match and views ranked passengers and the pickup route.
- **Passenger:** Registers a home location so that drivers can find them.
- **Admin (you and Fareena):** Loads the map data, adds, edits, deletes and searches student records, uses undo, and runs the benchmark.
- **Evaluator (Ma’am):** Watches the demonstration, tries different inputs and asks how the data structures work.

Explain what each user needs from the system and which features they are likely to use most.

### C. What Problem Does It Solve?

Identify the major challenges students face when they look for a carpool partner.

Consider problems such as:

- Students who live in the same direction travel alone because they don’t know about each other.
- WhatsApp and Facebook posts get buried, and nobody can search them by route.
- Someone who lives nearby can still be a bad match when a canal or a one-way road lies between the two homes.
- Good partners are missed because nobody checked the route.
- A driver does not know how many extra kilometres a pickup will add.
- With dozens of students and hundreds of junctions, the best match can’t be worked out by hand.
- Checking every driver against every passenger gets slow as more students join.
- Travelling alone costs more in fuel and puts more cars on the road.

Explain how RouteMates addresses each challenge. For any challenge it does not solve, say so.

### D. Which Data Structure Solves Which Problem?

This part is specific to a DSA project. The course guidelines say every data structure and algorithm must have a meaningful purpose, and that you must be able to explain your design decisions in the final evaluation.

| Product need | Data structure or algorithm |
| --- | --- |
| Store the roads around UET | Graph (adjacency list) |
| Hold each junction’s list of roads | Singly linked list |
| Find the shortest road distance from a driver | Dijkstra with a binary min-heap |
| Find the distance from every junction to UET in one run | Reverse Dijkstra |
| Find a student by registration number quickly | Hash table (chaining) |
| Serve ride requests in the order they arrive | Queue (circular array) |
| Undo the last change | Stack |
| Flag homes that can’t reach UET by road | BFS |
| Drop passengers who are clearly too far away | Haversine formula |
| Rank passengers by detour | Merge sort |
| Show only matches under a chosen detour | Binary search |

For each row, write in your own words:

- What would go wrong or become slow without it?
- Why is it a better fit than a simple Python list?
- What is its time complexity?

Then explain the detour formula, detour(d, p) = dist(d, p) + dist(p, U) − dist(d, U), using your own example with one driver and two passengers.

### E. What Goes In, and What Comes Out?

The guidelines list requirement analysis as the first development step: requirements, users, inputs, outputs and functionalities. Write these down:

- **Inputs:** Registration number, home location, driver or rider, seats, radius R, detour limit L and the chosen matching variant.
- **Outputs:** Ranked list of passengers, extra distance for each, pickup route on the map, and the benchmark results.
- **Functional requirements:** Add, update, delete and search students, undo, request a match, sort and filter matches, and compare the six variants.
- **Special cases:** Invalid input, a home that can’t reach UET, R = 0, a full car, and no match found.

## 3. Identify Market Gaps & Opportunities

Based on your research, identify where RouteMates can provide additional value.

Consider:

- Features that existing platforms do not provide well for students in Lahore.
- Whether any platform shows the driver the exact extra distance for each passenger.
- Whether platforms explain why two people were matched.
- Long sign-up or booking steps that could be simpler for students who share one destination.
- The advantage of a single fixed destination: one reverse Dijkstra from UET serves every request.
- Letting drivers choose their own radius and detour limit.
- Comparing six matching variants on speed, which is the academic strength of this project.
- A responsive website that works on a phone without installing an app.

Suggest at least five improvements or opportunities that could differentiate RouteMates. Mark each one as **build now** or **future work**. Anything outside the approved proposal, such as payments, chat, live tracking or AI features, should be future work because the deadline is Sunday.

## 4. Define Our Product’s Value Proposition

Write a short explanation, about 150 words, of why a UET student should choose RouteMates.

Your explanation should answer:

- What makes RouteMates useful?
- Why would a student switch from a WhatsApp group?
- How can it save time and reduce fuel cost?
- How does it protect the driver from a long detour?
- How does it help passengers who live a little farther away but on the driver’s route?
- What does it demonstrate about data structures and algorithms that an ordinary carpool app does not?

## 5. Prepare a Competitor Comparison

Complete this comparison table for all five platforms, then fill in the RouteMates column from the approved proposal.

| Compare | BlaBlaCar | Quick Ride | Liftshare | DriveLu | razacar | RouteMates |
| --- | --- | --- | --- | --- | --- | --- |
| Target users |  |  |  |  |  |  |
| Main features |  |  |  |  |  |  |
| User roles |  |  |  |  |  |  |
| How it matches people |  |  |  |  |  |  |
| Detour handling |  |  |  |  |  |  |
| Ranking and filters |  |  |  |  |  |  |
| Map and route display |  |  |  |  |  |  |
| Seats and requests |  |  |  |  |  |  |
| Verification and safety |  |  |  |  |  |  |
| Cost sharing |  |  |  |  |  |  |
| Web and mobile support |  |  |  |  |  |  |
| Available in Lahore |  |  |  |  |  |  |
| Unique features |  |  |  |  |  |  |
| Limitations |  |  |  |  |  |  |

Use information available from official websites, app store pages, documentation, demonstrations and other reliable sources. Write “not available” when a platform does not publish something, instead of making assumptions. Most platforms do not explain their matching algorithm publicly.

## 6. Final Research Report

Prepare a structured research document containing:

1. Introduction to carpooling and how UET students travel now.
2. Overview of BlaBlaCar.
3. Overview of Quick Ride.
4. Overview of Liftshare.
5. Overview of DriveLu.
6. Overview of razacar.
7. Competitor comparison table.
8. Answers to the main product questions:
   - Who is it for, and who pays?
   - Who uses it every day?
   - What problem does it solve?
9. Data structures and algorithms, with the purpose of each.
10. Requirements, inputs, outputs and special cases.
11. Gaps and opportunities.
12. Value proposition.
13. Suggestions for improving and differentiating RouteMates.
14. Sources and reference links.

Keep this report. Its problem, requirements and data structure sections can be reused in the final project report that the course requires.

## 7. Completion Criteria

This phase will be considered complete when:

- [ ] All five existing platforms have been researched.
- [ ] Their major features and user roles have been identified.
- [ ] The competitor comparison has been completed.
- [ ] The main product questions have been answered.
- [ ] The problems students face have been documented.
- [ ] At least five opportunities have been listed and marked build now or future work.
- [ ] Inputs, outputs, requirements and special cases have been written down.
- [ ] You can explain the purpose of all six data structures without notes.
- [ ] You can work out a detour by hand.
- [ ] The research report is complete.

## Important Instructions

- Do not start coding during this phase.
- Do not copy another platform’s complete design or functionality.
- Focus on how UET students actually travel. Ask a few classmates how they find rides.
- Use reliable sources and provide reference links.
- Explore actual apps or product demonstrations wherever available.
- Base your conclusions on research rather than assumptions.
- Write the data structure explanations yourself, because you will be asked about them in the evaluation.
- Stay within the approved proposal. The one change so far is a website instead of the Tkinter interface, so the data structures and algorithms must still be your own Python code.

The goal of this phase is to understand what we are building, who we are building it for, and why each data structure is needed.
