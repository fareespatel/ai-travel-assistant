import { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { Header } from './components/Header';
import LoginPage from './components/LoginPage';
import { PolicyUpload } from './components/PolicyUpload';
import { FlightSearch } from './components/FlightSearch';
import { SearchResults } from './components/SearchResults';
import { fetchCurrentPolicy } from './api/client';
import type { FlightSearchResponse, PolicyUploadResponse } from './types';

function AppContent() {
  const { isAuthenticated, isAdmin, isLoading } = useAuth();
  const [searchResults, setSearchResults] = useState<FlightSearchResponse | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [hasPolicy, setHasPolicy] = useState<boolean | null>(null);

  useEffect(() => {
    // Clear previous user's data on auth change
    setSearchResults(null);
    setHasPolicy(null);
    if (!isAuthenticated) return;
    fetchCurrentPolicy()
      .then(() => setHasPolicy(true))
      .catch(() => setHasPolicy(false));
  }, [isAuthenticated]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LoginPage />;
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="max-w-4xl mx-auto space-y-6">
          {/* Policy Upload - Admin Only */}
          {isAdmin && (
            <PolicyUpload
              onUploadSuccess={(response: PolicyUploadResponse) => {
                setHasPolicy(true);
              }}
              uploadedPolicy={null}
            />
          )}

          {/* Flight Search */}
          <FlightSearch
            onSearchResults={setSearchResults}
            isSearching={isSearching}
            setIsSearching={setIsSearching}
            hasPolicy={hasPolicy === true}
          />

          {/* Search Results */}
          <SearchResults results={searchResults} />
        </div>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
