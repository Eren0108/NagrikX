// MOCK: Seeded Dhanbad civic complaints and notifications for Phase 2 UI only.
import { CATEGORIES, SEVERITIES, STATUSES } from '../constants/categories'

const [ROAD, GARBAGE, WATER, DRAINAGE, STREETLIGHT] = CATEGORIES
const [PENDING, IN_PROGRESS, RESOLVED] = STATUSES
const [LOW, MEDIUM, HIGH] = SEVERITIES

export const DEPARTMENT_BY_CATEGORY = {
  [ROAD]: 'Public Works Dept (Roads)',
  [GARBAGE]: 'Solid Waste & Sanitation Dept',
  [WATER]: 'Water Supply Board',
  [DRAINAGE]: 'Stormwater & Drainage Dept',
  [STREETLIGHT]: 'Street Lighting Dept',
}

export const MOCK_TEST_INBOX = 'test-inbox@nagrikx.demo'

const MOCK_STORAGE_KEY = 'nagrikx_mock_complaints'
const MOCK_NOTIFICATIONS_KEY = 'nagrikx_mock_notifications'

export function loadMockComplaints() {
  try {
    const raw = localStorage.getItem(MOCK_STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed)) return parsed
    }
  } catch {
    // fall back to seeded list
  }
  return MOCK_COMPLAINTS
}

export function saveMockComplaints(list) {
  localStorage.setItem(MOCK_STORAGE_KEY, JSON.stringify(list))
}

export function loadMockNotifications() {
  try {
    const raw = localStorage.getItem(MOCK_NOTIFICATIONS_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed)) return parsed
    }
  } catch {
    // fall back to seeded notifications
  }
  return MOCK_NOTIFICATIONS
}

export function saveMockNotifications(list) {
  localStorage.setItem(MOCK_NOTIFICATIONS_KEY, JSON.stringify(list))
  window.dispatchEvent(new Event('nagrikx:notifications'))
}

export function addMockNotification(notification) {
  const existing = loadMockNotifications()
  saveMockNotifications([notification, ...existing])
}

export function markMockNotificationRead(id) {
  const next = loadMockNotifications().map((n) => (n.id === id ? { ...n, read: true } : n))
  saveMockNotifications(next)
}

export function markAllMockNotificationsRead(userEmail) {
  const next = loadMockNotifications().map((n) =>
    n.user === userEmail ? { ...n, read: true } : n,
  )
  saveMockNotifications(next)
}

export function formatEmailSentMessage({ complaintId, department, testMode }) {
  const shortId = complaintId.slice(-6)
  if (testMode) {
    return `Report #${shortId} for ${department} was delivered to the demo test inbox (${MOCK_TEST_INBOX}), not the real department.`
  }
  return `Report #${shortId} was emailed to ${department}.`
}

export const DHANBAD_CENTER = { lat: 23.7957, lng: 86.4304 }

export const MOCK_COMPLAINTS = [
  {
    id: 'nx-dhn-1001',
    title: 'Deep pothole near Bank More Chowk',
    description: 'Two-wheelers are skidding near the main traffic island due to a waterlogged crater.',
    category: ROAD,
    lat: 23.7885,
    lng: 86.4188,
    image: null,
    status: PENDING,
    severity: HIGH,
    verifications: 14,
    user: 'citizen@nagrikx.demo',
    created: '2026-11-28T09:15:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[ROAD],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-28T09:15:12Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1002',
    title: 'Overflowing garbage vat behind Hirapur Hatia',
    description: 'Waste has spilled onto the approach lane and has not been cleared for three days.',
    category: GARBAGE,
    lat: 23.8012,
    lng: 86.4362,
    image: null,
    status: IN_PROGRESS,
    severity: HIGH,
    verifications: 9,
    user: 'citizen@nagrikx.demo',
    created: '2026-11-27T11:30:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[GARBAGE],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-27T11:30:09Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1003',
    title: 'Pipeline leak opposite Steel Gate Market',
    description: 'Continuous potable water leakage flooding the roadside footpath near the bus stop.',
    category: WATER,
    lat: 23.8168,
    lng: 86.4519,
    image: null,
    status: PENDING,
    severity: HIGH,
    verifications: 11,
    user: 'ananya.r@dhanbad.local',
    created: '2026-11-28T06:40:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[WATER],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-28T06:40:08Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1004',
    title: 'Blocked stormwater drain on Luby Circular Road',
    description: 'Plastic silt has choked the culvert near the district office gate.',
    category: DRAINAGE,
    lat: 23.7991,
    lng: 86.4309,
    image: null,
    status: IN_PROGRESS,
    severity: MEDIUM,
    verifications: 6,
    user: 'citizen@nagrikx.demo',
    created: '2026-11-26T14:20:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[DRAINAGE],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-26T14:20:05Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1005',
    title: 'Three streetlights out near IIT (ISM) Main Gate',
    description: 'Stretch from the main gate toward Police Line is completely dark after 6 PM.',
    category: STREETLIGHT,
    lat: 23.8143,
    lng: 86.4412,
    image: null,
    status: RESOLVED,
    severity: MEDIUM,
    verifications: 8,
    user: 'citizen@nagrikx.demo',
    created: '2026-11-22T18:05:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[STREETLIGHT],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-22T18:05:11Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1006',
    title: 'Broken road shoulder near Saraidhela Thana',
    description: 'Asphalt edge has caved in along the left lane heading toward Koyla Nagar.',
    category: ROAD,
    lat: 23.8195,
    lng: 86.4621,
    image: null,
    status: IN_PROGRESS,
    severity: MEDIUM,
    verifications: 5,
    user: 'rohit.k@dhanbad.local',
    created: '2026-11-25T08:10:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[ROAD],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-25T08:10:07Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1007',
    title: 'Uncollected waste pile in Bartand Lane 4',
    description: 'Household waste bags accumulating near the corner transformer.',
    category: GARBAGE,
    lat: 23.8054,
    lng: 86.4281,
    image: null,
    status: RESOLVED,
    severity: LOW,
    verifications: 4,
    user: 'meera.s@dhanbad.local',
    created: '2026-11-20T07:50:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[GARBAGE],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-20T07:50:06Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1008',
    title: 'Burst supply valve near Jharia More',
    description: 'Low water pressure in nearby blocks due to leaking main junction.',
    category: WATER,
    lat: 23.7764,
    lng: 86.4153,
    image: null,
    status: PENDING,
    severity: MEDIUM,
    verifications: 7,
    user: 'vikram.d@dhanbad.local',
    created: '2026-11-28T13:00:00Z',
    email_status: {
      state: 'failed',
      department: DEPARTMENT_BY_CATEGORY[WATER],
      to: MOCK_TEST_INBOX,
      sent_at: null,
      attempts: 3,
      error: 'SMTP timeout after 3 attempts',
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1009',
    title: 'Open manhole cover at Dhansar Crossing',
    description: 'Missing drain slab near pedestrian crossing poses hazard at night.',
    category: DRAINAGE,
    lat: 23.7812,
    lng: 86.4095,
    image: null,
    status: PENDING,
    severity: HIGH,
    verifications: 16,
    user: 'citizen@nagrikx.demo',
    created: '2026-11-29T04:45:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[DRAINAGE],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-29T04:45:09Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1010',
    title: 'Flickering LED pole at Koyla Nagar Park',
    description: 'Pole #18 flickers continuously and shuts off after midnight.',
    category: STREETLIGHT,
    lat: 23.8221,
    lng: 86.4735,
    image: null,
    status: PENDING,
    severity: LOW,
    verifications: 2,
    user: 'sneha.p@dhanbad.local',
    created: '2026-11-27T19:40:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[STREETLIGHT],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-27T19:40:10Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1011',
    title: 'Cracked speed breaker near Police Line',
    description: 'Exposed rebar on damaged speed breaker near school zone.',
    category: ROAD,
    lat: 23.8087,
    lng: 86.4379,
    image: null,
    status: RESOLVED,
    severity: MEDIUM,
    verifications: 10,
    user: 'arjun.m@dhanbad.local',
    created: '2026-11-18T10:25:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[ROAD],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-18T10:25:08Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
  {
    id: 'nx-dhn-1012',
    title: 'Stagnant drain water at Matkuria Road',
    description: 'Drainage outflow blocked behind commercial complex causing foul smell.',
    category: DRAINAGE,
    lat: 23.7849,
    lng: 86.4027,
    image: null,
    status: RESOLVED,
    severity: LOW,
    verifications: 3,
    user: 'pooja.n@dhanbad.local',
    created: '2026-11-19T15:10:00Z',
    email_status: {
      state: 'sent',
      department: DEPARTMENT_BY_CATEGORY[DRAINAGE],
      to: MOCK_TEST_INBOX,
      sent_at: '2026-11-19T15:10:05Z',
      attempts: 1,
      error: null,
      test_mode: true,
    },
  },
]

export const MOCK_NOTIFICATIONS = [
  {
    id: 'notif-1009',
    user: 'citizen@nagrikx.demo',
    complaint_id: 'nx-dhn-1009',
    type: 'email_sent',
    message: formatEmailSentMessage({
      complaintId: 'nx-dhn-1009',
      department: DEPARTMENT_BY_CATEGORY[DRAINAGE],
      testMode: true,
    }),
    created: '2026-11-29T04:45:09Z',
    read: false,
  },
  {
    id: 'notif-1001',
    user: 'citizen@nagrikx.demo',
    complaint_id: 'nx-dhn-1001',
    type: 'email_sent',
    message: formatEmailSentMessage({
      complaintId: 'nx-dhn-1001',
      department: DEPARTMENT_BY_CATEGORY[ROAD],
      testMode: true,
    }),
    created: '2026-11-28T09:15:12Z',
    read: false,
  },
  {
    id: 'notif-1002',
    user: 'citizen@nagrikx.demo',
    complaint_id: 'nx-dhn-1002',
    type: 'email_sent',
    message: formatEmailSentMessage({
      complaintId: 'nx-dhn-1002',
      department: DEPARTMENT_BY_CATEGORY[GARBAGE],
      testMode: true,
    }),
    created: '2026-11-27T11:30:09Z',
    read: true,
  },
  {
    id: 'notif-1008',
    user: 'vikram.d@dhanbad.local',
    complaint_id: 'nx-dhn-1008',
    type: 'email_failed',
    message: `Delivery failed for report #${'nx-dhn-1008'.slice(-6)} to ${DEPARTMENT_BY_CATEGORY[WATER]} after 3 attempts.`,
    created: '2026-11-28T13:00:30Z',
    read: false,
  },
]
