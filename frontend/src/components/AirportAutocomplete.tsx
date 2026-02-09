import { useState, useEffect, useRef } from 'react'
import { MapPin, X, Loader2 } from 'lucide-react'
import { searchAirports } from '../api/client'
import type { AirportResult } from '../types'

interface AirportAutocompleteProps {
  label: string
  value: string // IATA code
  onChange: (iata: string) => void
  placeholder?: string
  excludeIata?: string // exclude this IATA from results (e.g., exclude origin when selecting destination)
}

export default function AirportAutocomplete({
  label,
  value,
  onChange,
  placeholder = 'Search airports...',
  excludeIata,
}: AirportAutocompleteProps) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<AirportResult[]>([])
  const [isOpen, setIsOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [selectedDisplay, setSelectedDisplay] = useState('')
  const [highlightIndex, setHighlightIndex] = useState(-1)
  const inputRef = useRef<HTMLInputElement>(null)
  const dropdownRef = useRef<HTMLDivElement>(null)
  const debounceRef = useRef<ReturnType<typeof setTimeout>>()

  // Debounced search
  useEffect(() => {
    if (query.length < 1) {
      setResults([])
      setIsOpen(false)
      return
    }

    setIsLoading(true)
    clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(async () => {
      try {
        const response = await searchAirports(query)
        let filtered = response.results
        if (excludeIata) {
          filtered = filtered.filter((a) => a.iata !== excludeIata)
        }
        setResults(filtered)
        setIsOpen(filtered.length > 0)
        setHighlightIndex(-1)
      } catch {
        setResults([])
      } finally {
        setIsLoading(false)
      }
    }, 300)

    return () => clearTimeout(debounceRef.current)
  }, [query, excludeIata])

  // Close dropdown on outside click
  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node) &&
        inputRef.current &&
        !inputRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClick)
    return () => document.removeEventListener('mousedown', handleClick)
  }, [])

  const selectAirport = (airport: AirportResult) => {
    onChange(airport.iata)
    setSelectedDisplay(`${airport.iata} - ${airport.city}`)
    setQuery('')
    setIsOpen(false)
    setResults([])
  }

  const clearSelection = () => {
    onChange('')
    setSelectedDisplay('')
    setQuery('')
    inputRef.current?.focus()
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!isOpen || results.length === 0) return

    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setHighlightIndex((prev) => Math.min(prev + 1, results.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setHighlightIndex((prev) => Math.max(prev - 1, 0))
    } else if (e.key === 'Enter' && highlightIndex >= 0) {
      e.preventDefault()
      selectAirport(results[highlightIndex])
    } else if (e.key === 'Escape') {
      setIsOpen(false)
    }
  }

  return (
    <div className="relative">
      <label className="block text-sm font-medium text-gray-700 mb-1">
        {label}
      </label>
      <div className="relative">
        <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        {value && selectedDisplay ? (
          <div className="w-full pl-9 pr-9 py-2.5 border border-gray-300 rounded-lg bg-gray-50 text-sm flex items-center">
            <span className="font-medium text-primary-700">
              {selectedDisplay}
            </span>
            <button
              type="button"
              onClick={clearSelection}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() =>
              query.length >= 1 && results.length > 0 && setIsOpen(true)
            }
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            className="w-full pl-9 pr-9 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition-colors text-sm"
          />
        )}
        {isLoading && !value && (
          <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 animate-spin" />
        )}
      </div>

      {/* Dropdown */}
      {isOpen && (
        <div
          ref={dropdownRef}
          className="absolute z-50 w-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg max-h-60 overflow-y-auto animate-dropdown"
        >
          {results.map((airport, index) => (
            <button
              key={airport.iata}
              type="button"
              onClick={() => selectAirport(airport)}
              className={`w-full px-3 py-2.5 text-left text-sm hover:bg-primary-50 flex items-center gap-2 transition-colors ${
                index === highlightIndex ? 'bg-primary-50' : ''
              }`}
            >
              <span className="font-mono font-bold text-primary-600 w-10">
                {airport.iata}
              </span>
              <span className="text-gray-700">{airport.city}</span>
              <span className="text-gray-400 text-xs ml-auto">
                {airport.country}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
