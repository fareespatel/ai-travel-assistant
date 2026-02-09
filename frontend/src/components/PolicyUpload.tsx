import { useState, useCallback } from 'react';
import {
  Upload,
  FileText,
  Check,
  ChevronDown,
  ChevronUp,
  Loader2,
  AlertCircle,
  Users,
} from 'lucide-react';
import { uploadPolicy } from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import type { PolicyUploadResponse } from '../types';
import { ROLE_LABELS, FLIGHT_CLASS_LABELS } from '../types';

interface PolicyUploadProps {
  onUploadSuccess: (response: PolicyUploadResponse) => void;
  uploadedPolicy: PolicyUploadResponse | null;
}

export function PolicyUpload({
  onUploadSuccess,
  uploadedPolicy,
}: PolicyUploadProps) {
  const { refreshUser } = useAuth();
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showRules, setShowRules] = useState(true);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    setError(null);

    const files = e.dataTransfer.files;
    if (files.length > 0) {
      await processFile(files[0]);
    }
  }, []);

  const handleFileSelect = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>) => {
      setError(null);
      const files = e.target.files;
      if (files && files.length > 0) {
        await processFile(files[0]);
      }
    },
    []
  );

  const processFile = async (file: File) => {
    const validTypes = ['application/pdf', 'text/plain'];
    const validExtensions = ['.pdf', '.txt'];
    const hasValidExtension = validExtensions.some((ext) =>
      file.name.toLowerCase().endsWith(ext)
    );

    if (!validTypes.includes(file.type) && !hasValidExtension) {
      setError('Please upload a PDF or TXT file');
      return;
    }

    setIsUploading(true);
    try {
      const response = await uploadPolicy(file);
      onUploadSuccess(response);
      setShowRules(true);
      // Refresh user to update policy_up_to_date status
      await refreshUser();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setIsUploading(false);
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      maximumFractionDigits: 0,
    }).format(amount);
  };

  const formatClasses = (classes: string[]) => {
    return classes
      .map(
        (c) => FLIGHT_CLASS_LABELS[c as keyof typeof FLIGHT_CLASS_LABELS] || c
      )
      .join(', ');
  };

  return (
    <section className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <div className="p-6">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
            <Upload className="w-4 h-4 text-primary-700" />
          </div>
          <h2 className="text-lg font-semibold text-gray-900">
            Upload Travel Policy
          </h2>
        </div>

        {!uploadedPolicy ? (
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`
              relative border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200
              ${
                isDragging
                  ? 'border-primary-500 bg-primary-50'
                  : 'border-gray-300 hover:border-gray-400 bg-gray-50'
              }
              ${isUploading ? 'pointer-events-none opacity-60' : ''}
            `}
          >
            <input
              type="file"
              accept=".pdf,.txt"
              onChange={handleFileSelect}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              disabled={isUploading}
            />

            <div className="flex flex-col items-center gap-3">
              {isUploading ? (
                <>
                  <Loader2 className="w-12 h-12 text-primary-500 animate-spin" />
                  <p className="text-gray-600 font-medium">
                    Processing policy with AI...
                  </p>
                  <p className="text-sm text-gray-500">
                    This may take a few seconds
                  </p>
                </>
              ) : (
                <>
                  <div className="w-12 h-12 bg-primary-100 rounded-full flex items-center justify-center">
                    <Upload className="w-6 h-6 text-primary-600" />
                  </div>
                  <div>
                    <p className="text-gray-900 font-medium">
                      Drop your policy PDF here or click to browse
                    </p>
                    <p className="text-sm text-gray-500 mt-1">
                      Supports PDF and TXT files
                    </p>
                  </div>
                </>
              )}
            </div>
          </div>
        ) : (
          <div className="bg-green-50 border border-green-200 rounded-xl p-4 animate-fade-in">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center">
                <Check className="w-5 h-5 text-green-600" />
              </div>
              <div className="flex-1">
                <p className="font-semibold text-green-900">
                  {uploadedPolicy.company_name}
                </p>
                <p className="text-sm text-green-700">
                  Policy v{uploadedPolicy.version} uploaded with{' '}
                  {uploadedPolicy.rules.length} role rules
                </p>
              </div>
              <button
                onClick={() => setShowRules(!showRules)}
                className="flex items-center gap-1 text-sm font-medium text-green-700 hover:text-green-800 px-3 py-1.5 rounded-lg hover:bg-green-100 transition-colors"
              >
                {showRules ? 'Hide' : 'Show'} Rules
                {showRules ? (
                  <ChevronUp className="w-4 h-4" />
                ) : (
                  <ChevronDown className="w-4 h-4" />
                )}
              </button>
            </div>

            {/* Employees invalidated notice */}
            {uploadedPolicy.employees_invalidated > 0 && (
              <div className="mt-3 flex items-center gap-2 text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
                <Users className="w-4 h-4 flex-shrink-0" />
                <span>
                  {uploadedPolicy.employees_invalidated} employee
                  {uploadedPolicy.employees_invalidated !== 1 ? 's' : ''}{' '}
                  flagged to re-search under updated policy
                </span>
              </div>
            )}
          </div>
        )}

        {error && (
          <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-4 flex items-center gap-3 animate-fade-in">
            <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        {uploadedPolicy && showRules && (
          <div className="mt-4 animate-fade-in">
            <div className="overflow-x-auto rounded-lg border border-gray-200">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                      Role
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                      Domestic Class
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                      Intl Class
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                      Budget
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                      Advance (D/I)
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {uploadedPolicy.rules.map((rule, index) => (
                    <tr key={index} className="hover:bg-gray-50">
                      <td className="px-4 py-3 text-sm font-medium text-gray-900">
                        {ROLE_LABELS[rule.role]}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {formatClasses(rule.domestic_flights.flight_classes)}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {formatClasses(rule.international_flights.flight_classes)}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {formatCurrency(rule.domestic_flights.max_budget_per_flight)}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">
                        {rule.domestic_flights.advance_booking_days}d / {rule.international_flights.advance_booking_days}d
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {uploadedPolicy.rules.some((r) => r.domestic_flights.notes || r.international_flights.notes) && (
              <div className="mt-3 space-y-2">
                {uploadedPolicy.rules
                  .filter((r) => r.domestic_flights.notes || r.international_flights.notes)
                  .map((rule, index) => (
                    <div
                      key={index}
                      className="flex items-start gap-2 text-sm text-gray-600"
                    >
                      <FileText className="w-4 h-4 text-gray-400 mt-0.5 flex-shrink-0" />
                      <span>
                        <strong>{ROLE_LABELS[rule.role]}:</strong>{' '}
                        {rule.domestic_flights.notes && `Domestic: ${rule.domestic_flights.notes}`}
                        {rule.domestic_flights.notes && rule.international_flights.notes && ' | '}
                        {rule.international_flights.notes && `Intl: ${rule.international_flights.notes}`}
                      </span>
                    </div>
                  ))}
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
