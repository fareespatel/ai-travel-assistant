import { Shield, AlertTriangle, CheckCircle2, XCircle } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'

interface PolicyStatusBannerProps {
  policyVersion?: number
  policyUpToDate?: boolean
  hasPolicy?: boolean
}

export default function PolicyStatusBanner({
  policyVersion,
  policyUpToDate,
  hasPolicy = true,
}: PolicyStatusBannerProps) {
  const { user } = useAuth()
  if (!user) return null

  if (!hasPolicy) {
    return (
      <div className="flex items-center gap-3 px-4 py-3 rounded-lg border text-sm bg-gray-50 border-gray-200 text-gray-600">
        <XCircle className="w-4 h-4 flex-shrink-0 text-gray-400" />
        <div className="flex-1">
          <span className="font-medium">{user.company_name}</span>
        </div>
        <span className="text-xs">No policy uploaded yet</span>
      </div>
    )
  }

  const isUpToDate = policyUpToDate ?? user.policy_up_to_date

  return (
    <div
      className={`flex items-center gap-3 px-4 py-3 rounded-lg border text-sm ${
        isUpToDate
          ? 'bg-green-50 border-green-200 text-green-800'
          : 'bg-amber-50 border-amber-200 text-amber-800'
      }`}
    >
      <Shield className="w-4 h-4 flex-shrink-0" />
      <div className="flex-1">
        <span className="font-medium">{user.company_name}</span>
        {policyVersion && (
          <span className="ml-1 text-xs opacity-70">v{policyVersion}</span>
        )}
      </div>
      <div className="flex items-center gap-1.5">
        {isUpToDate ? (
          <>
            <CheckCircle2 className="w-4 h-4 text-green-600" />
            <span className="text-xs">Policy up to date</span>
          </>
        ) : (
          <>
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            <span className="text-xs">Policy updated - search to refresh</span>
          </>
        )}
      </div>
    </div>
  )
}
