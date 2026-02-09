import {
  CheckCircle,
  XCircle,
  AlertTriangle,
  Clock,
  Plane,
  ArrowRight,
  ShieldCheck,
  ShieldAlert,
  Info,
} from 'lucide-react';
import PolicyStatusBanner from './PolicyStatusBanner';
import type { FlightSearchResponse, FlightResult } from '../types';
import { FLIGHT_CLASS_LABELS } from '../types';

interface SearchResultsProps {
  results: FlightSearchResponse | null;
}

export function SearchResults({ results }: SearchResultsProps) {
  if (!results) return null;

  const {
    flights,
    applied_rules,
    policy_version,
    policy_up_to_date,
    total_found,
    compliant_count,
  } = results;

  // Cap display at 15 flights
  const displayFlights = flights.slice(0, 15);
  const nonCompliantCount = total_found - compliant_count;

  return (
    <section className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden animate-fade-in">
      <div className="p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
            <Plane className="w-4 h-4 text-primary-700" />
          </div>
          <h2 className="text-lg font-semibold text-gray-900">Results</h2>
        </div>

        {/* Policy Status */}
        <div className="mb-4">
          <PolicyStatusBanner
            policyVersion={policy_version}
            policyUpToDate={policy_up_to_date}
          />
        </div>

        {/* Summary Bar */}
        <div className="flex items-center gap-4 mb-6 p-3 bg-gray-50 rounded-lg border border-gray-200">
          <div className="flex items-center gap-1.5 text-sm">
            <CheckCircle className="w-4 h-4 text-green-600" />
            <span className="font-medium text-green-700">
              {compliant_count} compliant
            </span>
          </div>
          <div className="w-px h-4 bg-gray-300" />
          <div className="flex items-center gap-1.5 text-sm">
            <XCircle className="w-4 h-4 text-red-500" />
            <span className="font-medium text-red-600">
              {nonCompliantCount} non-compliant
            </span>
          </div>
          <div className="w-px h-4 bg-gray-300" />
          <div className="text-sm text-gray-500">
            {total_found} total flights found
          </div>
          {policy_version && (
            <>
              <div className="w-px h-4 bg-gray-300" />
              <div className="text-sm text-gray-500">
                Policy v{policy_version}
              </div>
            </>
          )}
        </div>

        {/* Applied Rule Banner */}
        {applied_rules && (
          <div className="bg-primary-50 border border-primary-200 rounded-lg p-4 mb-6">
            <div className="flex items-start gap-3">
              <Info className="w-5 h-5 text-primary-600 mt-0.5 flex-shrink-0" />
              <div>
                <p className="font-medium text-primary-900">
                  Your Policy Rules
                </p>
                <p className="text-sm text-primary-700 mt-1">
                  Domestic:{' '}
                  {applied_rules.domestic_flights.flight_classes
                    .map(
                      (c) =>
                        FLIGHT_CLASS_LABELS[
                          c as keyof typeof FLIGHT_CLASS_LABELS
                        ] || c
                    )
                    .join(', ')}{' '}
                  / International:{' '}
                  {applied_rules.international_flights.flight_classes
                    .map(
                      (c) =>
                        FLIGHT_CLASS_LABELS[
                          c as keyof typeof FLIGHT_CLASS_LABELS
                        ] || c
                    )
                    .join(', ')}
                  , max{' '}
                  {new Intl.NumberFormat('en-US', {
                    style: 'currency',
                    currency: 'USD',
                  }).format(applied_rules.domestic_flights.max_budget_per_flight)}
                  , {applied_rules.domestic_flights.advance_booking_days}d / {applied_rules.international_flights.advance_booking_days}d advance booking
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Flight List */}
        <div className="space-y-4">
          {displayFlights.length > 0 ? (
            displayFlights.map((flight, index) => (
              <FlightCard
                key={flight.flight.id}
                result={flight}
                index={index}
              />
            ))
          ) : (
            <EmptyState message="No flights found for your search criteria." />
          )}
        </div>

        {/* Footer Summary */}
        <div className="mt-6 pt-4 border-t border-gray-200 text-sm text-gray-500 text-center">
          Showing {displayFlights.length} of {total_found} flights &middot;{' '}
          {compliant_count} compliant &middot; {nonCompliantCount} non-compliant
        </div>
      </div>
    </section>
  );
}

function FlightCard({
  result,
  index,
}: {
  result: FlightResult;
  index: number;
}) {
  const { flight, is_compliant, violations, compliance_score } = result;

  const formatTime = (isoString: string) => {
    return new Date(isoString).toLocaleTimeString('en-US', {
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
    });
  };

  const formatDuration = (minutes: number) => {
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    return `${hours}h ${mins}m`;
  };

  const softViolations = violations.filter((v) => v.severity === 'soft');
  const hardViolations = violations.filter((v) => v.severity === 'hard');

  const getComplianceBadge = () => {
    if (is_compliant) {
      return (
        <span className="compliance-tag-compliant inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-green-100 text-green-800 text-xs font-medium">
          <ShieldCheck className="w-3.5 h-3.5" />
          Compliant
        </span>
      );
    } else {
      return (
        <span className="compliance-tag-noncompliant inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-red-100 text-red-800 text-xs font-medium">
          <ShieldAlert className="w-3.5 h-3.5" />
          Non-Compliant
        </span>
      );
    }
  };

  // Compliance score bar color — matches badge (compliant = green, non-compliant = red)
  const getScoreColor = () => {
    return is_compliant ? 'bg-green-500' : 'bg-red-500';
  };

  return (
    <div
      className={`
        border rounded-xl p-4 transition-all animate-fade-in
        ${
          is_compliant
            ? 'border-gray-200 bg-white hover:shadow-md'
            : 'border-red-200 bg-red-50/50'
        }
      `}
      style={{ animationDelay: `${index * 50}ms` }}
    >
      {/* Header Row */}
      <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
            <Plane className="w-5 h-5 text-primary-600" />
          </div>
          <div>
            <p className="font-semibold text-gray-900">
              {flight.flight_number}
            </p>
            <p className="text-sm text-gray-500">{flight.airline}</p>
          </div>
        </div>
        <div className="text-right">
          <p className="text-xl font-bold text-gray-900">
            {new Intl.NumberFormat('en-US', {
              style: 'currency',
              currency: flight.currency,
            }).format(flight.price)}
          </p>
          <p className="text-sm text-gray-500">per person</p>
        </div>
      </div>

      {/* Flight Details */}
      <div className="flex items-center gap-4 py-3 border-t border-b border-gray-100">
        <div className="text-center">
          <p className="text-lg font-semibold text-gray-900">
            {formatTime(flight.departure_time)}
          </p>
          <p className="text-sm text-gray-500">{flight.origin}</p>
        </div>
        <div className="flex-1 flex flex-col items-center">
          <p className="text-xs text-gray-400">
            {formatDuration(flight.duration_minutes)}
          </p>
          <div className="w-full h-px bg-gray-300 my-1 relative">
            <ArrowRight className="w-4 h-4 text-gray-400 absolute -right-1 -top-2" />
          </div>
          <p className="text-xs text-gray-500">
            {flight.stops === 0
              ? 'Non-stop'
              : `${flight.stops} stop${flight.stops > 1 ? 's' : ''}`}
          </p>
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold text-gray-900">
            {formatTime(flight.arrival_time)}
          </p>
          <p className="text-sm text-gray-500">{flight.destination}</p>
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between flex-wrap gap-2 mt-3">
        <div className="flex items-center gap-3 text-sm text-gray-600">
          <span className="px-2 py-1 bg-gray-100 rounded text-xs font-medium">
            {FLIGHT_CLASS_LABELS[flight.flight_class]}
          </span>
          <span className="flex items-center gap-1">
            <Clock className="w-3.5 h-3.5" />
            {formatDuration(flight.duration_minutes)}
          </span>
        </div>
        <div className="flex items-center gap-3">
          {/* Compliance Score Bar */}
          <div className="flex items-center gap-2">
            <div className="w-16 h-1.5 bg-gray-200 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all ${getScoreColor()}`}
                style={{ width: `${compliance_score * 100}%` }}
              />
            </div>
            <span className="text-xs text-gray-500">
              {Math.round(compliance_score * 100)}%
            </span>
          </div>
          {getComplianceBadge()}
        </div>
      </div>

      {/* Hard violations (non-compliant flights) */}
      {hardViolations.length > 0 && (
        <div className="mt-3 pt-3 border-t border-red-200">
          <p className="text-sm font-medium text-red-800 mb-2">
            Policy Violations:
          </p>
          <ul className="space-y-1">
            {hardViolations.map((violation, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 text-sm text-red-700"
              >
                <XCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                <span>{violation.message}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Soft violations (warnings on compliant flights) */}
      {softViolations.length > 0 && (
        <div className={`mt-3 pt-3 border-t ${hardViolations.length > 0 ? 'border-red-200' : 'border-amber-200'}`}>
          <ul className="space-y-1">
            {softViolations.map((violation, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 text-sm text-amber-700"
              >
                <AlertTriangle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
                <span>{violation.message}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="text-center py-12 bg-gray-50 rounded-xl border border-dashed border-gray-300">
      <Plane className="w-12 h-12 text-gray-300 mx-auto mb-3" />
      <p className="text-gray-500">{message}</p>
    </div>
  );
}
