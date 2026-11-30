import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Crosshair,
  ImagePlus,
  Loader2,
  MapPin,
  Send,
  Sparkles,
  Trash2,
} from 'lucide-react'
import api, { getApiError } from '../api'
import CategorySelect from '../components/CategorySelect'
import MapPicker from '../components/MapPicker'
import Sidebar from '../components/Sidebar'
import { CATEGORIES, DEFAULT_SEVERITY, DEFAULT_STATUS } from '../constants/categories'
import { DHANBAD_CENTER } from '../data/mockData'

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const MAX_IMAGE_BYTES = 5 * 1024 * 1024
const POLL_INTERVAL_MS = 3000
const POLL_MAX_MS = 30000

function SubmitProgressCard({ submitted, timedOut, onReset }) {
  const emailState = submitted.email_status?.state || 'sending'
  const dept = submitted.email_status?.department || submitted.category
  const isSent = emailState === 'sent'
  const isFailed = emailState === 'failed'

  const steps = [
    { label: 'Submitted', detail: `Complaint #${submitted.id.slice(-6)} saved`, done: true },
    {
      label: 'Emailing department',
      detail: `Dispatching report.json & photo (${dept})`,
      done: isSent || isFailed,
      active: emailState === 'sending' && !timedOut,
    },
    {
      label: isFailed ? 'Email failed' : 'Sent',
      detail: isSent
        ? submitted.email_status.test_mode
          ? `Delivered to demo test inbox (${submitted.email_status.to})`
          : `Sent to ${submitted.email_status.to}`
        : isFailed
          ? submitted.email_status.error || 'Delivery failed'
          : timedOut
            ? 'Complaint saved. Check your dashboard for latest email status.'
            : 'Checking delivery status every 3s...',
      done: isSent,
      failed: isFailed,
    },
  ]

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <h2 className="text-lg font-bold text-slate-900 dark:text-white">
        Department Dispatch Status
      </h2>
      <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{submitted.title}</p>

      <ol className="mt-6 space-y-4">
        {steps.map((step) => (
          <li key={step.label} className="flex items-start gap-3">
            <span className="mt-0.5">
              {step.failed ? (
                <AlertTriangle className="h-5 w-5 text-rose-600 dark:text-rose-400" />
              ) : step.done ? (
                <CheckCircle2 className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
              ) : step.active ? (
                <Loader2 className="h-5 w-5 animate-spin text-indigo-600 dark:text-indigo-400" />
              ) : (
                <span className="block h-5 w-5 rounded-full border-2 border-slate-300 dark:border-slate-700" />
              )}
            </span>
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">{step.label}</p>
              <p className="text-xs text-slate-600 dark:text-slate-400">{step.detail}</p>
            </div>
          </li>
        ))}
      </ol>

      <div className="mt-6 flex flex-wrap gap-3 border-t border-slate-100 pt-4 dark:border-slate-800">
        <Link
          to="/dashboard"
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700"
        >
          Go to Dashboard
        </Link>
        <button
          type="button"
          onClick={onReset}
          className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          Report Another Issue
        </button>
      </div>
    </div>
  )
}

export default function Report() {
  const [title, setTitle] = useState('')
  const [category, setCategory] = useState(CATEGORIES[0])
  const [description, setDescription] = useState('')
  const [coords, setCoords] = useState(DHANBAD_CENTER)
  const [imageFile, setImageFile] = useState(null)
  const [imagePreview, setImagePreview] = useState(null)
  const [imageError, setImageError] = useState('')
  const [gpsLoading, setGpsLoading] = useState(false)
  const [gpsStatus, setGpsStatus] = useState('')
  const [errors, setErrors] = useState({})
  const [submitError, setSubmitError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitted, setSubmitted] = useState(null)
  const [pollTimedOut, setPollTimedOut] = useState(false)
  const [nearbyMatches, setNearbyMatches] = useState([])
  const [verifyingId, setVerifyingId] = useState(null)
  const [verifiedNotice, setVerifiedNotice] = useState('')
  const [aiSuggestion, setAiSuggestion] = useState(null)
  const [aiAccepted, setAiAccepted] = useState(false)
  const [aiDismissed, setAiDismissed] = useState(false)
  const [classifying, setClassifying] = useState(false)

  const submittedId = submitted?.id
  const submittedEmailState = submitted?.email_status?.state

  useEffect(() => {
    if (!submittedId || submittedEmailState !== 'sending') return

    const startedAt = Date.now()
    const pollTimer = setInterval(async () => {
      try {
        const { data } = await api.get(`/complaints/${submittedId}`)
        setSubmitted(data)
        if (data.email_status?.state !== 'sending') {
          window.dispatchEvent(new Event('nagrikx:notifications'))
          clearInterval(pollTimer)
          return
        }
      } catch {
        // continue until timeout window ends
      }
      if (Date.now() - startedAt >= POLL_MAX_MS) {
        setPollTimedOut(true)
        clearInterval(pollTimer)
      }
    }, POLL_INTERVAL_MS)

    return () => clearInterval(pollTimer)
  }, [submittedId, submittedEmailState])

  async function handleImageChange(e) {
    setImageError('')
    setAiSuggestion(null)
    setAiAccepted(false)
    setAiDismissed(false)
    const file = e.target.files?.[0]
    if (!file) return

    if (!ALLOWED_TYPES.includes(file.type)) {
      setImageError('Only JPG, PNG, or WebP images are allowed.')
      return
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setImageError('Image must be 5 MB or smaller.')
      return
    }

    setImageFile(file)
    const reader = new FileReader()
    reader.onload = () => {
      setImagePreview(typeof reader.result === 'string' ? reader.result : null)
    }
    reader.readAsDataURL(file)

    const classifyForm = new FormData()
    classifyForm.append('image', file)
    setClassifying(true)
    try {
      const { data } = await api.post('/classify', classifyForm)
      if (data?.category) {
        setAiSuggestion({
          category: data.category,
          confidence: data.confidence,
        })
      }
    } catch {
      // Silently continue with manual selection if classifier is unavailable (e.g. 503)
    } finally {
      setClassifying(false)
    }
  }

  function clearImage() {
    setImageFile(null)
    setImagePreview(null)
    setImageError('')
    setAiSuggestion(null)
    setAiAccepted(false)
    setAiDismissed(false)
    setClassifying(false)
  }

  function handleUseGps() {
    setGpsStatus('')
    if (!navigator.geolocation) {
      setGpsStatus('Geolocation is not supported by this browser. Drag or click the map pin.')
      return
    }

    setGpsLoading(true)
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoords({
          lat: Number(position.coords.latitude.toFixed(6)),
          lng: Number(position.coords.longitude.toFixed(6)),
        })
        setGpsLoading(false)
        setGpsStatus('GPS location captured.')
      },
      (err) => {
        setGpsLoading(false)
        setGpsStatus(
          err.code === err.PERMISSION_DENIED
            ? 'Location permission denied. Drag or click the map pin instead.'
            : 'Unable to fetch GPS location. Drag or click the map pin instead.',
        )
      },
      { enableHighAccuracy: true, timeout: 10000 },
    )
  }

  function validate() {
    const next = {}
    if (title.trim().length < 5) {
      next.title = 'Enter a short title (at least 5 characters).'
    }
    if (!category) {
      next.category = 'Select a category.'
    }
    if (description.trim().length < 10) {
      next.description = 'Describe the issue in at least 10 characters.'
    }
    setErrors(next)
    return Object.keys(next).length === 0
  }

  async function submitComplaint() {
    const formData = new FormData()
    formData.append('title', title.trim())
    formData.append('description', description.trim())
    formData.append('category', category)
    formData.append('lat', String(coords.lat))
    formData.append('lng', String(coords.lng))
    if (imageFile) {
      formData.append('image', imageFile)
    }
    if (aiSuggestion?.category) {
      formData.append(
        'ai_prediction',
        JSON.stringify({
          category: aiSuggestion.category,
          confidence: aiSuggestion.confidence,
          accepted: aiAccepted,
        }),
      )
    }

    setSubmitting(true)
    try {
      const { data } = await api.post('/complaints', formData)
      setNearbyMatches([])
      setPollTimedOut(false)
      setSubmitted({
        id: data.id,
        title: title.trim(),
        category,
        email_status: data.email_status || { state: 'sending' },
      })
    } catch (err) {
      setSubmitError(getApiError(err, 'Failed to submit complaint.'))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setSubmitError('')
    setVerifiedNotice('')
    if (!validate()) return

    setSubmitting(true)
    try {
      const { data } = await api.get('/complaints/nearby', {
        params: { lat: coords.lat, lng: coords.lng, category },
      })
      if (Array.isArray(data) && data.length > 0) {
        setNearbyMatches(data)
        setSubmitting(false)
        return
      }
    } catch {
      // If duplicate check fails, proceed with normal submission
    }
    setSubmitting(false)
    await submitComplaint()
  }

  async function handleVerifyExisting(existingId) {
    setVerifyingId(existingId)
    setSubmitError('')
    try {
      const { data } = await api.post(`/complaints/${existingId}/verify`)
      setNearbyMatches([])
      setVerifiedNotice(
        `Verified existing complaint #${existingId.slice(-6)} (${data.verifications} verifications).`,
      )
    } catch (err) {
      setSubmitError(getApiError(err, 'Could not verify existing complaint.'))
    } finally {
      setVerifyingId(null)
    }
  }

  function resetForm() {
    setSubmitted(null)
    setPollTimedOut(false)
    setNearbyMatches([])
    setVerifiedNotice('')
    setSubmitError('')
    setTitle('')
    setDescription('')
    setCategory(CATEGORIES[0])
    setCoords(DHANBAD_CENTER)
    clearImage()
    setGpsStatus('')
    setErrors({})
  }

  return (
    <Sidebar>
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Report a Civic Issue
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Pin the issue location in Dhanbad and attach a photo for faster resolution.
          </p>
        </div>

        {submitted ? (
          <SubmitProgressCard
            submitted={submitted}
            timedOut={pollTimedOut}
            onReset={resetForm}
          />
        ) : (
          <form
            onSubmit={handleSubmit}
            noValidate
            className="space-y-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6 dark:border-slate-800 dark:bg-slate-900"
          >
            {submitError && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700 dark:border-rose-800/60 dark:bg-rose-950/50 dark:text-rose-300"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{submitError}</span>
              </div>
            )}

            {verifiedNotice && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/50 dark:text-emerald-200">
                <span>{verifiedNotice}</span>
                <Link to="/dashboard" className="text-xs font-semibold underline">
                  Go to Dashboard
                </Link>
              </div>
            )}

            {nearbyMatches.length > 0 && (
              <div
                role="region"
                aria-label="Possible duplicate complaint"
                className="space-y-3 rounded-xl border border-amber-300 bg-amber-50/80 p-4 dark:border-amber-800/70 dark:bg-amber-950/40"
              >
                <div>
                  <p className="text-sm font-semibold text-amber-900 dark:text-amber-200">
                    Is this the same issue?
                  </p>
                  <p className="mt-0.5 text-xs text-amber-800 dark:text-amber-300">
                    We found {nearbyMatches.length} open {category} report(s) within 50 m of this pin.
                  </p>
                </div>

                <ul className="space-y-2">
                  {nearbyMatches.map((m) => (
                    <li
                      key={m.id}
                      className="flex flex-col gap-2 rounded-lg border border-amber-200 bg-white p-3 sm:flex-row sm:items-center sm:justify-between dark:border-amber-900/60 dark:bg-slate-900"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-900 dark:text-white">
                          {m.title}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {m.distance_m} m away • {m.status} • {m.verifications ?? 0} verifications
                        </p>
                      </div>
                      <button
                        type="button"
                        disabled={verifyingId === m.id}
                        onClick={() => handleVerifyExisting(m.id)}
                        className="shrink-0 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-amber-700 disabled:opacity-60"
                      >
                        {verifyingId === m.id ? 'Verifying...' : 'Verify Existing'}
                      </button>
                    </li>
                  ))}
                </ul>

                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={submitComplaint}
                    className="rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-semibold text-amber-900 transition hover:bg-amber-100 disabled:opacity-60 dark:border-amber-700 dark:bg-slate-950 dark:text-amber-200 dark:hover:bg-slate-800"
                  >
                    No, submit anyway
                  </button>
                  <button
                    type="button"
                    onClick={() => setNearbyMatches([])}
                    className="rounded-lg px-3 py-1.5 text-xs font-medium text-amber-800 hover:underline dark:text-amber-300"
                  >
                    Dismiss
                  </button>
                </div>
              </div>
            )}

            <div>
              <label
                htmlFor="report-title"
                className="block text-sm font-medium text-slate-700 dark:text-slate-200"
              >
                Issue Title
              </label>
              <input
                id="report-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Waterlogged pothole near Bank More"
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
              {errors.title && (
                <p className="mt-1 text-xs font-medium text-rose-600 dark:text-rose-400">
                  {errors.title}
                </p>
              )}
            </div>

            <CategorySelect
              value={category}
              onChange={(nextCat) => {
                setCategory(nextCat)
                setNearbyMatches([])
                if (aiSuggestion && nextCat !== aiSuggestion.category) {
                  setAiAccepted(false)
                }
              }}
              error={errors.category}
            />

            {classifying && (
              <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-400">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-600 dark:text-indigo-400" />
                Analyzing photo for category suggestion...
              </div>
            )}

            {aiSuggestion?.category && !aiDismissed && (
              <div className="flex flex-col gap-2 rounded-xl border border-indigo-200 bg-indigo-50/70 p-3.5 sm:flex-row sm:items-center sm:justify-between dark:border-indigo-900/60 dark:bg-indigo-950/40">
                <div className="flex items-center gap-2 text-xs font-medium text-indigo-900 dark:text-indigo-200">
                  <Sparkles className="h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-400" />
                  <span>
                    AI suggests: <strong>{aiSuggestion.category}</strong> (
                    {Math.round(aiSuggestion.confidence * 100)}%)
                  </span>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setCategory(aiSuggestion.category)
                      setAiAccepted(true)
                      setNearbyMatches([])
                    }}
                    className="rounded-lg bg-indigo-600 px-3 py-1 text-xs font-semibold text-white transition hover:bg-indigo-700"
                  >
                    {aiAccepted && category === aiSuggestion.category ? 'Accepted' : 'Accept'}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setAiAccepted(false)
                      setAiDismissed(true)
                    }}
                    className="rounded-lg border border-indigo-200 bg-white px-3 py-1 text-xs font-medium text-indigo-800 transition hover:bg-indigo-100 dark:border-indigo-800 dark:bg-slate-900 dark:text-indigo-200 dark:hover:bg-slate-800"
                  >
                    Choose another
                  </button>
                </div>
              </div>
            )}

            <div>
              <label
                htmlFor="report-description"
                className="block text-sm font-medium text-slate-700 dark:text-slate-200"
              >
                Description
              </label>
              <textarea
                id="report-description"
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the exact landmark, severity, and impact on commuters or residents..."
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
              {errors.description && (
                <p className="mt-1 text-xs font-medium text-rose-600 dark:text-rose-400">
                  {errors.description}
                </p>
              )}
            </div>

            <div>
              <span className="block text-sm font-medium text-slate-700 dark:text-slate-200">
                Photo (optional, JPG/PNG/WebP up to 5 MB)
              </span>
              {imagePreview ? (
                <div className="mt-2 space-y-2">
                  <img
                    src={imagePreview}
                    alt="Complaint preview"
                    className="max-h-56 w-full rounded-xl border border-slate-200 object-cover dark:border-slate-800"
                  />
                  <div className="flex items-center justify-between gap-2 text-xs text-slate-600 dark:text-slate-400">
                    <span className="truncate">{imageFile?.name}</span>
                    <button
                      type="button"
                      onClick={clearImage}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 font-medium text-rose-600 transition hover:bg-rose-50 dark:border-slate-700 dark:text-rose-400 dark:hover:bg-rose-950/40"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Remove
                    </button>
                  </div>
                </div>
              ) : (
                <label className="mt-2 flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center transition hover:border-indigo-400 hover:bg-indigo-50/30 dark:border-slate-700 dark:bg-slate-950 dark:hover:border-indigo-600">
                  <ImagePlus className="h-6 w-6 text-slate-400" />
                  <span className="mt-2 text-sm font-medium text-slate-700 dark:text-slate-300">
                    Click to upload site photo
                  </span>
                  <span className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    JPG, PNG, or WebP
                  </span>
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={handleImageChange}
                    className="sr-only"
                  />
                </label>
              )}
              {imageError && (
                <p className="mt-1.5 text-xs font-medium text-rose-600 dark:text-rose-400">
                  {imageError}
                </p>
              )}
            </div>

            <div className="space-y-3">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <span className="block text-sm font-medium text-slate-700 dark:text-slate-200">
                    Location Pin
                  </span>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Click anywhere on the map or drag the pin to adjust coordinates.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleUseGps}
                  disabled={gpsLoading}
                  className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  <Crosshair className="h-3.5 w-3.5" />
                  {gpsLoading ? 'Locating...' : 'Use my GPS'}
                </button>
              </div>

              <MapPicker
                lat={coords.lat}
                lng={coords.lng}
                category={category}
                onChange={(nextCoords) => {
                  setCoords(nextCoords)
                  setNearbyMatches([])
                }}
              />

              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-800 dark:bg-slate-950">
                <span className="inline-flex items-center gap-1.5 font-mono text-slate-700 dark:text-slate-300">
                  <MapPin className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                  Lat: {coords.lat.toFixed(6)} | Lng: {coords.lng.toFixed(6)}
                </span>
                {gpsStatus && (
                  <span className="text-slate-600 dark:text-slate-400">{gpsStatus}</span>
                )}
              </div>
            </div>

            <div className="flex flex-col-reverse gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center sm:justify-between dark:border-slate-800">
              <span className="text-xs text-slate-500 dark:text-slate-400">
                New reports start as {DEFAULT_STATUS} ({DEFAULT_SEVERITY} severity).
              </span>
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
              >
                {submitting ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
                {submitting ? 'Submitting...' : 'Submit Complaint'}
              </button>
            </div>
          </form>
        )}
      </div>
    </Sidebar>
  )
}
