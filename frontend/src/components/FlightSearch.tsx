import { useState } from 'react';
import { Search, AlertCircle } from 'lucide-react';
import AirportAutocomplete from './AirportAutocomplete';
import PolicyStatusBanner from './PolicyStatusBanner';
import { searchFlights } from '../api/client';
import type { FlightSearchResponse } from '../types';

interface FlightSearchProps {
  onSearchResults: (results: FlightSearchResponse) => void;
  isSearching: boolean;
  setIsSearching: (value: boolean) => void;
  hasPolicy: boolean;
}

export default function FlightSearch({
  onSearchResults,
  isSearching,
  setIsSearching,
  hasPolicy,
}: FlightSearchProps) {
  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [departureDate, setDepartureDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 7);
    return d.toISOString().split('T')[0];
  });
  const [returnDate, setReturnDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 12);
    return d.toISOString().split('T')[0];
  });
  const [passengers, setPassengers] = useState(1);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!origin || !destination) {
      setError('Please select both origin and destination airports');
      return;
    }
    setError(null);
    setIsSearching(true);
    try {
      const results = await searchFlights({
        origin,
        destination,
        departure_date: departureDate,
        return_date: returnDate,
        passengers,
      });
      onSearchResults(results);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed');
    } finally {
      setIsSearching(false);
    }
  };

  const today = new Date().toISOString().split('T')[0];

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center gap-2 mb-4">
        <Search className="w-5 h-5 text-primary-600" />
        <h2 className="text-lg font-semibold text-gray-900">Search Flights</h2>
      </div>

      <PolicyStatusBanner hasPolicy={hasPolicy} />

      {!hasPolicy && (
        <p className="mt-3 text-sm text-gray-500">
          Flight search is available once your company admin uploads a travel policy.
        </p>
      )}

      {error && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-red-700 text-sm">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          {error}
        </div>
      )}

      {hasPolicy && (
        <form onSubmit={handleSearch} className="mt-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <AirportAutocomplete
              label="From"
              value={origin}
              onChange={setOrigin}
              placeholder="Search origin airport..."
              excludeIata={destination}
            />
            <AirportAutocomplete
              label="To"
              value={destination}
              onChange={setDestination}
              placeholder="Search destination airport..."
              excludeIata={origin}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Departure Date
              </label>
              <input
                type="date"
                value={departureDate}
                onChange={(e) => setDepartureDate(e.target.value)}
                min={today}
                required
                className="w-full px-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition-colors text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Return Date
              </label>
              <input
                type="date"
                value={returnDate}
                onChange={(e) => setReturnDate(e.target.value)}
                min={departureDate}
                className="w-full px-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition-colors text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Passengers
              </label>
              <input
                type="number"
                value={passengers}
                onChange={(e) =>
                  setPassengers(
                    Math.max(1, Math.min(9, parseInt(e.target.value) || 1))
                  )
                }
                min={1}
                max={9}
                className="w-full px-3 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition-colors text-sm"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isSearching || !origin || !destination}
            className="w-full py-3 bg-primary-600 text-white rounded-lg font-medium hover:bg-primary-700 focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {isSearching ? (
              <>
                <span className="animate-spin w-5 h-5 border-2 border-white border-t-transparent rounded-full" />
                Searching...
              </>
            ) : (
              <>
                <Search className="w-4 h-4" />
                Search Flights
              </>
            )}
          </button>
        </form>
      )}
    </div>
  );
}

// Also export as named export for backward compatibility
export { FlightSearch };
