# UI control coverage

Generated from the runs in the real browsers. A control counts as used when the test clicked it or typed into it and then
checked what happened. The same control on two pages counts twice. Names of people and numbers are replaced.

For the controls that change something, the test looks at eight things: it is visible, has a name, can be reached, does its
action, shows a message, saves the right row in MySQL, refuses wrong input, and does not run twice on a double click.
The last two apply to forms and saving buttons only.

- Chrome/159.0.8154.113: 501 of 501 used.
- Edg/159.0.4402.78: 501 of 501 used.

| ID | Page | Kind | Control | Chrome | Edge |
| --- | --- | --- | --- | --- | --- |
| UI-001 | `/` | button | Create an account | used | used |
| UI-002 | `/` | button | Log in | used | used |
| UI-003 | `/` | link | / | used | used |
| UI-004 | `/admin` | button | Log out | used | used |
| UI-005 | `/admin` | button | Menu | used | used |
| UI-006 | `/admin` | field | Records per page: | used | used |
| UI-007 | `/admin` | link | /admin | used | used |
| UI-008 | `/admin` | link | /admin/audit | used | used |
| UI-009 | `/admin` | link | /admin/benchmark | used | used |
| UI-010 | `/admin` | link | /admin/bookings | used | used |
| UI-011 | `/admin` | link | /admin/drivers | used | used |
| UI-012 | `/admin` | link | /admin/lab | used | used |
| UI-013 | `/admin` | link | /admin/map | used | used |
| UI-014 | `/admin` | link | /admin/profile | used | used |
| UI-015 | `/admin` | link | /admin/rides | used | used |
| UI-016 | `/admin` | link | /admin/students | used | used |
| UI-017 | `/admin` | sort | Action | used | used |
| UI-018 | `/admin` | sort | Admin | used | used |
| UI-019 | `/admin` | sort | Details | used | used |
| UI-020 | `/admin` | sort | Reason | used | used |
| UI-021 | `/admin` | sort | Record | used | used |
| UI-022 | `/admin` | sort | Time | used | used |
| UI-023 | `/admin/audit` | button | Log out | used | used |
| UI-024 | `/admin/audit` | button | Menu | used | used |
| UI-025 | `/admin/audit` | button | Next page | used | used |
| UI-026 | `/admin/audit` | button | Previous page | used | used |
| UI-027 | `/admin/audit` | field | Records per page: | used | used |
| UI-028 | `/admin/audit` | field | Search the log | used | used |
| UI-029 | `/admin/audit` | link | /admin | used | used |
| UI-030 | `/admin/audit` | link | /admin/audit | used | used |
| UI-031 | `/admin/audit` | link | /admin/benchmark | used | used |
| UI-032 | `/admin/audit` | link | /admin/bookings | used | used |
| UI-033 | `/admin/audit` | link | /admin/drivers | used | used |
| UI-034 | `/admin/audit` | link | /admin/lab | used | used |
| UI-035 | `/admin/audit` | link | /admin/map | used | used |
| UI-036 | `/admin/audit` | link | /admin/profile | used | used |
| UI-037 | `/admin/audit` | link | /admin/rides | used | used |
| UI-038 | `/admin/audit` | link | /admin/students | used | used |
| UI-039 | `/admin/audit` | sort | Action | used | used |
| UI-040 | `/admin/audit` | sort | Admin | used | used |
| UI-041 | `/admin/audit` | sort | Details | used | used |
| UI-042 | `/admin/audit` | sort | Reason | used | used |
| UI-043 | `/admin/audit` | sort | Record | used | used |
| UI-044 | `/admin/audit` | sort | Time | used | used |
| UI-045 | `/admin/benchmark` | button | # students | used | used |
| UI-046 | `/admin/benchmark` | button | Export CSV | used | used |
| UI-047 | `/admin/benchmark` | button | Log out | used | used |
| UI-048 | `/admin/benchmark` | button | Menu | used | used |
| UI-049 | `/admin/benchmark` | link | /admin | used | used |
| UI-050 | `/admin/benchmark` | link | /admin/audit | used | used |
| UI-051 | `/admin/benchmark` | link | /admin/benchmark | used | used |
| UI-052 | `/admin/benchmark` | link | /admin/bookings | used | used |
| UI-053 | `/admin/benchmark` | link | /admin/drivers | used | used |
| UI-054 | `/admin/benchmark` | link | /admin/lab | used | used |
| UI-055 | `/admin/benchmark` | link | /admin/map | used | used |
| UI-056 | `/admin/benchmark` | link | /admin/profile | used | used |
| UI-057 | `/admin/benchmark` | link | /admin/rides | used | used |
| UI-058 | `/admin/benchmark` | link | /admin/students | used | used |
| UI-059 | `/admin/bookings` | button | Cancel booking | used | used |
| UI-060 | `/admin/bookings` | button | Close | used | used |
| UI-061 | `/admin/bookings` | button | Go back | used | used |
| UI-062 | `/admin/bookings` | button | Log out | used | used |
| UI-063 | `/admin/bookings` | button | Manage | used | used |
| UI-064 | `/admin/bookings` | button | Menu | used | used |
| UI-065 | `/admin/bookings` | field | Reason (required) | used | used |
| UI-066 | `/admin/bookings` | field | Records per page: | used | used |
| UI-067 | `/admin/bookings` | field | Status | used | used |
| UI-068 | `/admin/bookings` | field | Student, driver or email | used | used |
| UI-069 | `/admin/bookings` | link | /admin | used | used |
| UI-070 | `/admin/bookings` | link | /admin/audit | used | used |
| UI-071 | `/admin/bookings` | link | /admin/benchmark | used | used |
| UI-072 | `/admin/bookings` | link | /admin/bookings | used | used |
| UI-073 | `/admin/bookings` | link | /admin/drivers | used | used |
| UI-074 | `/admin/bookings` | link | /admin/lab | used | used |
| UI-075 | `/admin/bookings` | link | /admin/map | used | used |
| UI-076 | `/admin/bookings` | link | /admin/profile | used | used |
| UI-077 | `/admin/bookings` | link | /admin/rides | used | used |
| UI-078 | `/admin/bookings` | link | /admin/students | used | used |
| UI-079 | `/admin/bookings` | sort | Detour | used | used |
| UI-080 | `/admin/bookings` | sort | Driver | used | used |
| UI-081 | `/admin/bookings` | sort | Leaves | used | used |
| UI-082 | `/admin/bookings` | sort | No. | used | used |
| UI-083 | `/admin/bookings` | sort | Status | used | used |
| UI-084 | `/admin/bookings` | sort | Student | used | used |
| UI-085 | `/admin/drivers` | button | Approve account | used | used |
| UI-086 | `/admin/drivers` | button | Approve vehicle | used | used |
| UI-087 | `/admin/drivers` | button | Change to Student | used | used |
| UI-088 | `/admin/drivers` | button | Close | used | used |
| UI-089 | `/admin/drivers` | button | Deactivate account | used | used |
| UI-090 | `/admin/drivers` | button | Go back | used | used |
| UI-091 | `/admin/drivers` | button | Log out | used | used |
| UI-092 | `/admin/drivers` | button | Manage | used | used |
| UI-093 | `/admin/drivers` | button | Menu | used | used |
| UI-094 | `/admin/drivers` | button | Reactivate account | used | used |
| UI-095 | `/admin/drivers` | button | Reject account | used | used |
| UI-096 | `/admin/drivers` | button | Reject vehicle | used | used |
| UI-097 | `/admin/drivers` | button | Reset password | used | used |
| UI-098 | `/admin/drivers` | button | Suspend account | used | used |
| UI-099 | `/admin/drivers` | field | Name or email | used | used |
| UI-100 | `/admin/drivers` | field | Reason (optional) | used | used |
| UI-101 | `/admin/drivers` | field | Reason (required) | used | used |
| UI-102 | `/admin/drivers` | field | Records per page: | used | used |
| UI-103 | `/admin/drivers` | field | Status | used | used |
| UI-104 | `/admin/drivers` | link | /admin | used | used |
| UI-105 | `/admin/drivers` | link | /admin/audit | used | used |
| UI-106 | `/admin/drivers` | link | /admin/benchmark | used | used |
| UI-107 | `/admin/drivers` | link | /admin/bookings | used | used |
| UI-108 | `/admin/drivers` | link | /admin/drivers | used | used |
| UI-109 | `/admin/drivers` | link | /admin/lab | used | used |
| UI-110 | `/admin/drivers` | link | /admin/map | used | used |
| UI-111 | `/admin/drivers` | link | /admin/profile | used | used |
| UI-112 | `/admin/drivers` | link | /admin/rides | used | used |
| UI-113 | `/admin/drivers` | link | /admin/students | used | used |
| UI-114 | `/admin/drivers` | sort | Email | used | used |
| UI-115 | `/admin/drivers` | sort | Name | used | used |
| UI-116 | `/admin/drivers` | sort | Registered | used | used |
| UI-117 | `/admin/drivers` | sort | Status | used | used |
| UI-118 | `/admin/drivers` | sort | Vehicle | used | used |
| UI-119 | `/admin/lab` | button | Log out | used | used |
| UI-120 | `/admin/lab` | button | Menu | used | used |
| UI-121 | `/admin/lab` | button | Run the variants | used | used |
| UI-122 | `/admin/lab` | field | Ride offer | used | used |
| UI-123 | `/admin/lab` | link | /admin | used | used |
| UI-124 | `/admin/lab` | link | /admin/audit | used | used |
| UI-125 | `/admin/lab` | link | /admin/benchmark | used | used |
| UI-126 | `/admin/lab` | link | /admin/bookings | used | used |
| UI-127 | `/admin/lab` | link | /admin/drivers | used | used |
| UI-128 | `/admin/lab` | link | /admin/lab | used | used |
| UI-129 | `/admin/lab` | link | /admin/map | used | used |
| UI-130 | `/admin/lab` | link | /admin/profile | used | used |
| UI-131 | `/admin/lab` | link | /admin/rides | used | used |
| UI-132 | `/admin/lab` | link | /admin/students | used | used |
| UI-133 | `/admin/login` | button | Log in | used | used |
| UI-134 | `/admin/login` | field | Email | used | used |
| UI-135 | `/admin/login` | field | Password | used | used |
| UI-136 | `/admin/login` | link | / | used | used |
| UI-137 | `/admin/map` | button | Log out | used | used |
| UI-138 | `/admin/map` | button | Menu | used | used |
| UI-139 | `/admin/map` | link | /admin | used | used |
| UI-140 | `/admin/map` | link | /admin/audit | used | used |
| UI-141 | `/admin/map` | link | /admin/benchmark | used | used |
| UI-142 | `/admin/map` | link | /admin/bookings | used | used |
| UI-143 | `/admin/map` | link | /admin/drivers | used | used |
| UI-144 | `/admin/map` | link | /admin/lab | used | used |
| UI-145 | `/admin/map` | link | /admin/map | used | used |
| UI-146 | `/admin/map` | link | /admin/profile | used | used |
| UI-147 | `/admin/map` | link | /admin/rides | used | used |
| UI-148 | `/admin/map` | link | /admin/students | used | used |
| UI-149 | `/admin/map` | map | Zoom in | used | used |
| UI-150 | `/admin/map` | map | Zoom out | used | used |
| UI-151 | `/admin/profile` | button | Change password | used | used |
| UI-152 | `/admin/profile` | button | Log out | used | used |
| UI-153 | `/admin/profile` | button | Menu | used | used |
| UI-154 | `/admin/profile` | button | Save name | used | used |
| UI-155 | `/admin/profile` | field | Current password | used | used |
| UI-156 | `/admin/profile` | field | Full name | used | used |
| UI-157 | `/admin/profile` | field | New password | used | used |
| UI-158 | `/admin/profile` | field | Repeat the new password | used | used |
| UI-159 | `/admin/profile` | link | /admin | used | used |
| UI-160 | `/admin/profile` | link | /admin/audit | used | used |
| UI-161 | `/admin/profile` | link | /admin/benchmark | used | used |
| UI-162 | `/admin/profile` | link | /admin/bookings | used | used |
| UI-163 | `/admin/profile` | link | /admin/drivers | used | used |
| UI-164 | `/admin/profile` | link | /admin/lab | used | used |
| UI-165 | `/admin/profile` | link | /admin/map | used | used |
| UI-166 | `/admin/profile` | link | /admin/profile | used | used |
| UI-167 | `/admin/profile` | link | /admin/rides | used | used |
| UI-168 | `/admin/profile` | link | /admin/students | used | used |
| UI-169 | `/admin/rides` | button | Cancel offer | used | used |
| UI-170 | `/admin/rides` | button | Cancel request | used | used |
| UI-171 | `/admin/rides` | button | Close | used | used |
| UI-172 | `/admin/rides` | button | Go back | used | used |
| UI-173 | `/admin/rides` | button | Log out | used | used |
| UI-174 | `/admin/rides` | button | Manage | used | used |
| UI-175 | `/admin/rides` | button | Menu | used | used |
| UI-176 | `/admin/rides` | field | Driver, email or place | used | used |
| UI-177 | `/admin/rides` | field | Reason (required) | used | used |
| UI-178 | `/admin/rides` | field | Records per page: | used | used |
| UI-179 | `/admin/rides` | field | Status | used | used |
| UI-180 | `/admin/rides` | field | Student, email or place | used | used |
| UI-181 | `/admin/rides` | link | /admin | used | used |
| UI-182 | `/admin/rides` | link | /admin/audit | used | used |
| UI-183 | `/admin/rides` | link | /admin/benchmark | used | used |
| UI-184 | `/admin/rides` | link | /admin/bookings | used | used |
| UI-185 | `/admin/rides` | link | /admin/drivers | used | used |
| UI-186 | `/admin/rides` | link | /admin/lab | used | used |
| UI-187 | `/admin/rides` | link | /admin/map | used | used |
| UI-188 | `/admin/rides` | link | /admin/profile | used | used |
| UI-189 | `/admin/rides` | link | /admin/rides | used | used |
| UI-190 | `/admin/rides` | link | /admin/students | used | used |
| UI-191 | `/admin/rides` | sort | Driver | used | used |
| UI-192 | `/admin/rides` | sort | Leaves | used | used |
| UI-193 | `/admin/rides` | sort | No. | used | used |
| UI-194 | `/admin/rides` | sort | Pickup | used | used |
| UI-195 | `/admin/rides` | sort | Seats free | used | used |
| UI-196 | `/admin/rides` | sort | Start | used | used |
| UI-197 | `/admin/rides` | sort | Status | used | used |
| UI-198 | `/admin/rides` | sort | Student | used | used |
| UI-199 | `/admin/rides` | tab | Ride offers | used | used |
| UI-200 | `/admin/rides` | tab | Ride requests | used | used |
| UI-201 | `/admin/students` | button | Approve account | used | used |
| UI-202 | `/admin/students` | button | Change to Driver | used | used |
| UI-203 | `/admin/students` | button | Close | used | used |
| UI-204 | `/admin/students` | button | Deactivate account | used | used |
| UI-205 | `/admin/students` | button | Go back | used | used |
| UI-206 | `/admin/students` | button | I have written it down | used | used |
| UI-207 | `/admin/students` | button | Log out | used | used |
| UI-208 | `/admin/students` | button | Manage | used | used |
| UI-209 | `/admin/students` | button | Menu | used | used |
| UI-210 | `/admin/students` | button | Reactivate account | used | used |
| UI-211 | `/admin/students` | button | Reject account | used | used |
| UI-212 | `/admin/students` | button | Reset password | used | used |
| UI-213 | `/admin/students` | button | Suspend account | used | used |
| UI-214 | `/admin/students` | field | Name or email | used | used |
| UI-215 | `/admin/students` | field | Reason (optional) | used | used |
| UI-216 | `/admin/students` | field | Reason (required) | used | used |
| UI-217 | `/admin/students` | field | Records per page: | used | used |
| UI-218 | `/admin/students` | field | Status | used | used |
| UI-219 | `/admin/students` | link | /admin | used | used |
| UI-220 | `/admin/students` | link | /admin/audit | used | used |
| UI-221 | `/admin/students` | link | /admin/benchmark | used | used |
| UI-222 | `/admin/students` | link | /admin/bookings | used | used |
| UI-223 | `/admin/students` | link | /admin/drivers | used | used |
| UI-224 | `/admin/students` | link | /admin/lab | used | used |
| UI-225 | `/admin/students` | link | /admin/map | used | used |
| UI-226 | `/admin/students` | link | /admin/profile | used | used |
| UI-227 | `/admin/students` | link | /admin/rides | used | used |
| UI-228 | `/admin/students` | link | /admin/students | used | used |
| UI-229 | `/admin/students` | sort | Email | used | used |
| UI-230 | `/admin/students` | sort | Name | used | used |
| UI-231 | `/admin/students` | sort | Registered | used | used |
| UI-232 | `/admin/students` | sort | Status | used | used |
| UI-233 | `/driver` | button | Log out | used | used |
| UI-234 | `/driver` | button | Menu | used | used |
| UI-235 | `/driver` | button | Messages | used | used |
| UI-236 | `/driver` | button | Offer a Ride | used | used |
| UI-237 | `/driver` | link | /driver | used | used |
| UI-238 | `/driver` | link | /driver/bookings | used | used |
| UI-239 | `/driver` | link | /driver/offer | used | used |
| UI-240 | `/driver` | link | /driver/offers | used | used |
| UI-241 | `/driver` | link | /driver/offers/# | used | used |
| UI-242 | `/driver` | link | /driver/profile | used | used |
| UI-243 | `/driver` | link | /driver/vehicle | used | used |
| UI-244 | `/driver/bookings` | button | Accept | used | used |
| UI-245 | `/driver/bookings` | button | Cancel this seat | used | used |
| UI-246 | `/driver/bookings` | button | Go back | used | used |
| UI-247 | `/driver/bookings` | button | Log out | used | used |
| UI-248 | `/driver/bookings` | button | Menu | used | used |
| UI-249 | `/driver/bookings` | button | Messages | used | used |
| UI-250 | `/driver/bookings` | button | Reject | used | used |
| UI-251 | `/driver/bookings` | link | /driver | used | used |
| UI-252 | `/driver/bookings` | link | /driver/bookings | used | used |
| UI-253 | `/driver/bookings` | link | /driver/offer | used | used |
| UI-254 | `/driver/bookings` | link | /driver/offers | used | used |
| UI-255 | `/driver/bookings` | link | /driver/offers/# | used | used |
| UI-256 | `/driver/bookings` | link | /driver/profile | used | used |
| UI-257 | `/driver/bookings` | link | /driver/vehicle | used | used |
| UI-258 | `/driver/login` | button | Log in | used | used |
| UI-259 | `/driver/login` | field | Email | used | used |
| UI-260 | `/driver/login` | field | Password | used | used |
| UI-261 | `/driver/login` | link | / | used | used |
| UI-262 | `/driver/login` | link | /driver/register | used | used |
| UI-263 | `/driver/notifications` | button | Log out | used | used |
| UI-264 | `/driver/notifications` | button | Menu | used | used |
| UI-265 | `/driver/notifications` | button | Messages | used | used |
| UI-266 | `/driver/notifications` | link | /driver | used | used |
| UI-267 | `/driver/notifications` | link | /driver/bookings | used | used |
| UI-268 | `/driver/notifications` | link | /driver/offer | used | used |
| UI-269 | `/driver/notifications` | link | /driver/offers | used | used |
| UI-270 | `/driver/notifications` | link | /driver/offers/# | used | used |
| UI-271 | `/driver/notifications` | link | /driver/profile | used | used |
| UI-272 | `/driver/notifications` | link | /driver/vehicle | used | used |
| UI-273 | `/driver/offer` | button | Change something | used | used |
| UI-274 | `/driver/offer` | button | Close | used | used |
| UI-275 | `/driver/offer` | button | Date | used | used |
| UI-276 | `/driver/offer` | button | Departure time | used | used |
| UI-277 | `/driver/offer` | button | Go to Vehicle | used | used |
| UI-278 | `/driver/offer` | button | Log out | used | used |
| UI-279 | `/driver/offer` | button | Menu | used | used |
| UI-280 | `/driver/offer` | button | Messages | used | used |
| UI-281 | `/driver/offer` | button | Publish offer | used | used |
| UI-282 | `/driver/offer` | button | Review my offer | used | used |
| UI-283 | `/driver/offer` | field | Area | used | used |
| UI-284 | `/driver/offer` | field | Date | used | used |
| UI-285 | `/driver/offer` | field | Departure time | used | used |
| UI-286 | `/driver/offer` | field | Free seats | used | used |
| UI-287 | `/driver/offer` | field | L: longest detour | used | used |
| UI-288 | `/driver/offer` | field | Name of this place | used | used |
| UI-289 | `/driver/offer` | field | R: farthest pickup by road | used | used |
| UI-290 | `/driver/offer` | link | /driver | used | used |
| UI-291 | `/driver/offer` | link | /driver/bookings | used | used |
| UI-292 | `/driver/offer` | link | /driver/offer | used | used |
| UI-293 | `/driver/offer` | link | /driver/offers | used | used |
| UI-294 | `/driver/offer` | link | /driver/profile | used | used |
| UI-295 | `/driver/offer` | link | /driver/vehicle | used | used |
| UI-296 | `/driver/offer` | map | Zoom in | used | used |
| UI-297 | `/driver/offer` | map | Zoom out | used | used |
| UI-298 | `/driver/offers` | button | Log out | used | used |
| UI-299 | `/driver/offers` | button | Menu | used | used |
| UI-300 | `/driver/offers` | button | Messages | used | used |
| UI-301 | `/driver/offers` | button | Offer a Ride | used | used |
| UI-302 | `/driver/offers` | link | /driver | used | used |
| UI-303 | `/driver/offers` | link | /driver/bookings | used | used |
| UI-304 | `/driver/offers` | link | /driver/offer | used | used |
| UI-305 | `/driver/offers` | link | /driver/offers | used | used |
| UI-306 | `/driver/offers` | link | /driver/offers/# | used | used |
| UI-307 | `/driver/offers` | link | /driver/profile | used | used |
| UI-308 | `/driver/offers` | link | /driver/vehicle | used | used |
| UI-309 | `/driver/offers/#` | button | Accept | used | used |
| UI-310 | `/driver/offers/#` | button | Cancel offer | used | used |
| UI-311 | `/driver/offers/#` | button | Cancel this seat | used | used |
| UI-312 | `/driver/offers/#` | button | Edit | used | used |
| UI-313 | `/driver/offers/#` | button | Go back | used | used |
| UI-314 | `/driver/offers/#` | button | Log out | used | used |
| UI-315 | `/driver/offers/#` | button | Mark as completed | used | used |
| UI-316 | `/driver/offers/#` | button | Menu | used | used |
| UI-317 | `/driver/offers/#` | button | Messages | used | used |
| UI-318 | `/driver/offers/#` | button | My Ride Offers | used | used |
| UI-319 | `/driver/offers/#` | button | Refresh | used | used |
| UI-320 | `/driver/offers/#` | button | Reject | used | used |
| UI-321 | `/driver/offers/#` | button | Show this route | used | used |
| UI-322 | `/driver/offers/#` | link | /driver | used | used |
| UI-323 | `/driver/offers/#` | link | /driver/bookings | used | used |
| UI-324 | `/driver/offers/#` | link | /driver/offer | used | used |
| UI-325 | `/driver/offers/#` | link | /driver/offers | used | used |
| UI-326 | `/driver/offers/#` | link | /driver/profile | used | used |
| UI-327 | `/driver/offers/#` | link | /driver/vehicle | used | used |
| UI-328 | `/driver/offers/#` | map | Zoom in | used | used |
| UI-329 | `/driver/offers/#` | map | Zoom out | used | used |
| UI-330 | `/driver/offers/#` | slider | Longest detour shown | used | used |
| UI-331 | `/driver/offers/#/edit` | button | Back to the offer | used | used |
| UI-332 | `/driver/offers/#/edit` | button | Change something | used | used |
| UI-333 | `/driver/offers/#/edit` | button | Date | used | used |
| UI-334 | `/driver/offers/#/edit` | button | Departure time | used | used |
| UI-335 | `/driver/offers/#/edit` | button | Log out | used | used |
| UI-336 | `/driver/offers/#/edit` | button | Menu | used | used |
| UI-337 | `/driver/offers/#/edit` | button | Messages | used | used |
| UI-338 | `/driver/offers/#/edit` | button | Review my offer | used | used |
| UI-339 | `/driver/offers/#/edit` | button | Save changes | used | used |
| UI-340 | `/driver/offers/#/edit` | field | Area | used | used |
| UI-341 | `/driver/offers/#/edit` | field | Date | used | used |
| UI-342 | `/driver/offers/#/edit` | field | Departure time | used | used |
| UI-343 | `/driver/offers/#/edit` | field | Free seats | used | used |
| UI-344 | `/driver/offers/#/edit` | field | L: longest detour | used | used |
| UI-345 | `/driver/offers/#/edit` | field | Name of this place | used | used |
| UI-346 | `/driver/offers/#/edit` | field | R: farthest pickup by road | used | used |
| UI-347 | `/driver/offers/#/edit` | link | /driver | used | used |
| UI-348 | `/driver/offers/#/edit` | link | /driver/bookings | used | used |
| UI-349 | `/driver/offers/#/edit` | link | /driver/offer | used | used |
| UI-350 | `/driver/offers/#/edit` | link | /driver/offers | used | used |
| UI-351 | `/driver/offers/#/edit` | link | /driver/profile | used | used |
| UI-352 | `/driver/offers/#/edit` | link | /driver/vehicle | used | used |
| UI-353 | `/driver/offers/#/edit` | map | Zoom in | used | used |
| UI-354 | `/driver/offers/#/edit` | map | Zoom out | used | used |
| UI-355 | `/driver/profile` | button | Change password | used | used |
| UI-356 | `/driver/profile` | button | Log out | used | used |
| UI-357 | `/driver/profile` | button | Menu | used | used |
| UI-358 | `/driver/profile` | button | Messages | used | used |
| UI-359 | `/driver/profile` | button | Save name and place | used | used |
| UI-360 | `/driver/profile` | field | Area | used | used |
| UI-361 | `/driver/profile` | field | Current password | used | used |
| UI-362 | `/driver/profile` | field | Full name | used | used |
| UI-363 | `/driver/profile` | field | Name of this place | used | used |
| UI-364 | `/driver/profile` | field | New password | used | used |
| UI-365 | `/driver/profile` | field | Repeat the new password | used | used |
| UI-366 | `/driver/profile` | link | /driver | used | used |
| UI-367 | `/driver/profile` | link | /driver/bookings | used | used |
| UI-368 | `/driver/profile` | link | /driver/offer | used | used |
| UI-369 | `/driver/profile` | link | /driver/offers | used | used |
| UI-370 | `/driver/profile` | link | /driver/profile | used | used |
| UI-371 | `/driver/profile` | link | /driver/vehicle | used | used |
| UI-372 | `/driver/profile` | map | Zoom in | used | used |
| UI-373 | `/driver/profile` | map | Zoom out | used | used |
| UI-374 | `/driver/register` | button | Car | used | used |
| UI-375 | `/driver/register` | button | Close | used | used |
| UI-376 | `/driver/register` | button | Create account | used | used |
| UI-377 | `/driver/register` | button | Go to the login | used | used |
| UI-378 | `/driver/register` | button | Motorcycle | used | used |
| UI-379 | `/driver/register` | field | Color | used | used |
| UI-380 | `/driver/register` | field | Full name | used | used |
| UI-381 | `/driver/register` | field | Make | used | used |
| UI-382 | `/driver/register` | field | Model | used | used |
| UI-383 | `/driver/register` | field | Passenger seats without the driver | used | used |
| UI-384 | `/driver/register` | field | Password | used | used |
| UI-385 | `/driver/register` | field | Repeat the password | used | used |
| UI-386 | `/driver/register` | field | UET email | used | used |
| UI-387 | `/driver/register` | field | Vehicle registration number | used | used |
| UI-388 | `/driver/register` | link | / | used | used |
| UI-389 | `/driver/register` | link | /driver/login | used | used |
| UI-390 | `/driver/vehicle` | button | Car | used | used |
| UI-391 | `/driver/vehicle` | button | Go back | used | used |
| UI-392 | `/driver/vehicle` | button | Log out | used | used |
| UI-393 | `/driver/vehicle` | button | Menu | used | used |
| UI-394 | `/driver/vehicle` | button | Messages | used | used |
| UI-395 | `/driver/vehicle` | button | Motorcycle | used | used |
| UI-396 | `/driver/vehicle` | button | Replace vehicle | used | used |
| UI-397 | `/driver/vehicle` | button | Send to the Admin | used | used |
| UI-398 | `/driver/vehicle` | field | Color | used | used |
| UI-399 | `/driver/vehicle` | field | Make | used | used |
| UI-400 | `/driver/vehicle` | field | Model | used | used |
| UI-401 | `/driver/vehicle` | field | Passenger seats without the driver | used | used |
| UI-402 | `/driver/vehicle` | field | Vehicle registration number | used | used |
| UI-403 | `/driver/vehicle` | link | /driver | used | used |
| UI-404 | `/driver/vehicle` | link | /driver/bookings | used | used |
| UI-405 | `/driver/vehicle` | link | /driver/offer | used | used |
| UI-406 | `/driver/vehicle` | link | /driver/offers | used | used |
| UI-407 | `/driver/vehicle` | link | /driver/profile | used | used |
| UI-408 | `/driver/vehicle` | link | /driver/vehicle | used | used |
| UI-409 | `/student` | button | Find a Ride | used | used |
| UI-410 | `/student` | button | Log out | used | used |
| UI-411 | `/student` | button | Menu | used | used |
| UI-412 | `/student` | button | Messages | used | used |
| UI-413 | `/student` | link | /student | used | used |
| UI-414 | `/student` | link | /student/find | used | used |
| UI-415 | `/student` | link | /student/profile | used | used |
| UI-416 | `/student` | link | /student/requests | used | used |
| UI-417 | `/student` | link | /student/requests/# | used | used |
| UI-418 | `/student/find` | button | Change something | used | used |
| UI-419 | `/student/find` | button | Close | used | used |
| UI-420 | `/student/find` | button | Date | used | used |
| UI-421 | `/student/find` | button | Departure time | used | used |
| UI-422 | `/student/find` | button | Find matching rides | used | used |
| UI-423 | `/student/find` | button | Log out | used | used |
| UI-424 | `/student/find` | button | Menu | used | used |
| UI-425 | `/student/find` | button | Messages | used | used |
| UI-426 | `/student/find` | button | Review my request | used | used |
| UI-427 | `/student/find` | field | Area | used | used |
| UI-428 | `/student/find` | field | Date | used | used |
| UI-429 | `/student/find` | field | Departure time | used | used |
| UI-430 | `/student/find` | field | Name of this place | used | used |
| UI-431 | `/student/find` | link | /student | used | used |
| UI-432 | `/student/find` | link | /student/find | used | used |
| UI-433 | `/student/find` | link | /student/profile | used | used |
| UI-434 | `/student/find` | link | /student/requests | used | used |
| UI-435 | `/student/find` | map | Zoom in | used | used |
| UI-436 | `/student/find` | map | Zoom out | used | used |
| UI-437 | `/student/login` | button | Log in | used | used |
| UI-438 | `/student/login` | field | Email | used | used |
| UI-439 | `/student/login` | field | Password | used | used |
| UI-440 | `/student/login` | link | / | used | used |
| UI-441 | `/student/login` | link | /student/register | used | used |
| UI-442 | `/student/notifications` | button | Log out | used | used |
| UI-443 | `/student/notifications` | button | Menu | used | used |
| UI-444 | `/student/notifications` | button | Messages | used | used |
| UI-445 | `/student/notifications` | link | /student | used | used |
| UI-446 | `/student/notifications` | link | /student/find | used | used |
| UI-447 | `/student/notifications` | link | /student/profile | used | used |
| UI-448 | `/student/notifications` | link | /student/requests | used | used |
| UI-449 | `/student/notifications` | link | /student/requests/# | used | used |
| UI-450 | `/student/profile` | button | Change password | used | used |
| UI-451 | `/student/profile` | button | Close | used | used |
| UI-452 | `/student/profile` | button | Log out | used | used |
| UI-453 | `/student/profile` | button | Menu | used | used |
| UI-454 | `/student/profile` | button | Messages | used | used |
| UI-455 | `/student/profile` | button | Save name and place | used | used |
| UI-456 | `/student/profile` | field | Area | used | used |
| UI-457 | `/student/profile` | field | Current password | used | used |
| UI-458 | `/student/profile` | field | Full name | used | used |
| UI-459 | `/student/profile` | field | Name of this place | used | used |
| UI-460 | `/student/profile` | field | New password | used | used |
| UI-461 | `/student/profile` | field | Repeat the new password | used | used |
| UI-462 | `/student/profile` | link | /student | used | used |
| UI-463 | `/student/profile` | link | /student/find | used | used |
| UI-464 | `/student/profile` | link | /student/profile | used | used |
| UI-465 | `/student/profile` | link | /student/requests | used | used |
| UI-466 | `/student/profile` | map | Zoom in | used | used |
| UI-467 | `/student/profile` | map | Zoom out | used | used |
| UI-468 | `/student/register` | button | Create account | used | used |
| UI-469 | `/student/register` | button | Go to the login | used | used |
| UI-470 | `/student/register` | field | Full name | used | used |
| UI-471 | `/student/register` | field | Password | used | used |
| UI-472 | `/student/register` | field | Repeat the password | used | used |
| UI-473 | `/student/register` | field | UET email | used | used |
| UI-474 | `/student/register` | link | / | used | used |
| UI-475 | `/student/register` | link | /student/login | used | used |
| UI-476 | `/student/requests` | button | Find a Ride | used | used |
| UI-477 | `/student/requests` | button | Log out | used | used |
| UI-478 | `/student/requests` | button | Menu | used | used |
| UI-479 | `/student/requests` | button | Messages | used | used |
| UI-480 | `/student/requests` | link | /student | used | used |
| UI-481 | `/student/requests` | link | /student/find | used | used |
| UI-482 | `/student/requests` | link | /student/profile | used | used |
| UI-483 | `/student/requests` | link | /student/requests | used | used |
| UI-484 | `/student/requests` | link | /student/requests/# | used | used |
| UI-485 | `/student/requests/#` | button | Ask for a seat | used | used |
| UI-486 | `/student/requests/#` | button | Cancel my seat | used | used |
| UI-487 | `/student/requests/#` | button | Cancel request | used | used |
| UI-488 | `/student/requests/#` | button | Cancel this request | used | used |
| UI-489 | `/student/requests/#` | button | Go back | used | used |
| UI-490 | `/student/requests/#` | button | Log out | used | used |
| UI-491 | `/student/requests/#` | button | Menu | used | used |
| UI-492 | `/student/requests/#` | button | Messages | used | used |
| UI-493 | `/student/requests/#` | button | My Ride Requests | used | used |
| UI-494 | `/student/requests/#` | button | Refresh | used | used |
| UI-495 | `/student/requests/#` | button | Withdraw my question | used | used |
| UI-496 | `/student/requests/#` | link | /student | used | used |
| UI-497 | `/student/requests/#` | link | /student/find | used | used |
| UI-498 | `/student/requests/#` | link | /student/profile | used | used |
| UI-499 | `/student/requests/#` | link | /student/requests | used | used |
| UI-500 | `/student/requests/#` | map | Zoom in | used | used |
| UI-501 | `/student/requests/#` | map | Zoom out | used | used |
