import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { AuthProvider, useAuth } from './context/AuthContext';
import { CartProvider } from './context/CartContext';
import Navbar from './components/Navbar';
import CartSidebar from './components/CartSidebar';
import Home from './pages/Home';
import Dashboard from './pages/Dashboard';
import Catalog from './pages/Catalog';
import Recommendations from './pages/Recommendations';
import ABTesting from './pages/ABTesting';
import Fairness from './pages/Fairness';
import AdminPanel from './pages/AdminPanel';
import Login from './pages/Login';
import Signup from './pages/Signup';

// Prism Loading Spinner
function PageSpinner() {
  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '80vh', flexDirection: 'column', gap: 24 }}>
      <div className="loader" />
      <p style={{ color: 'var(--text-secondary)', fontWeight: 600, letterSpacing: '0.05em' }}>QUANTUM CORE INITIALIZING</p>
    </div>
  );
}

// Protected route
function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <PageSpinner />;
  if (!user) return <Navigate to={`/login?from=${encodeURIComponent(location.pathname)}`} replace />;
  return children;
}

// Admin route
function AdminRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <PageSpinner />;
  if (!user) return <Navigate to={`/login?from=${encodeURIComponent(location.pathname)}`} replace />;
  if (!user.is_admin) return <Navigate to="/" replace />;
  return children;
}

function GlobalFooter() {
  return (
    <footer className="footer">
      <div className="container">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 32 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
              <div style={{
                background: 'var(--primary-gradient)',
                borderRadius: 10,
                padding: '6px 14px',
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                boxShadow: '0 10px 20px rgba(139,92,246,0.3)'
              }}>
                <span style={{ fontSize: 18 }}>🐛</span>
                <span style={{ fontSize: 14, fontWeight: 900, color: '#fff', letterSpacing: '0.05em' }}>DEBUG SQUAD</span>
              </div>
            </div>
            <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
              Next-generation behavioral AI & dynamic pricing intelligence.<br />
              Architected for precision.
            </p>
          </div>
          
          <div style={{ display: 'flex', gap: 40, alignItems: 'center' }}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <span style={{ fontSize: 11, fontWeight: 800, color: 'var(--text-primary)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Platform</span>
              <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>© {new Date().getFullYear()} FutureCart AI</span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <span style={{ fontSize: 11, fontWeight: 800, color: 'var(--text-primary)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Region</span>
              <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>INR Protocol (₹)</span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <span style={{ fontSize: 11, fontWeight: 800, color: 'var(--text-primary)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Engineer</span>
              <span style={{ fontSize: 12, color: 'var(--accent-cyan)', fontWeight: 700 }}>Debug Squad</span>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}

function AppRoutes() {
  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Mesh Gradient Background */}
      <div className="prism-bg" />
      
      <Navbar />
      <CartSidebar />
      
      <main style={{ flex: 1, position: 'relative', zIndex: 1 }}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route
            path="/dashboard"
            element={<ProtectedRoute><Dashboard /></ProtectedRoute>}
          />
          <Route path="/catalog" element={<Catalog />} />
          <Route path="/recommendations" element={<Recommendations />} />
          <Route path="/ab-testing" element={<ABTesting />} />
          <Route path="/fairness" element={<Fairness />} />
          <Route
            path="/admin"
            element={<AdminRoute><AdminPanel /></AdminRoute>}
          />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      
      <GlobalFooter />
    </div>
  );
}

export default function App() {
  return (
    <Router>
      <AuthProvider>
        <CartProvider>
          <AppRoutes />
          <Toaster
            position="top-right"
            toastOptions={{
              style: {
                background: 'rgba(10, 10, 10, 0.8)',
                backdropFilter: 'blur(16px)',
                color: '#fff',
                border: '1px solid rgba(255,255,255,0.08)',
                borderRadius: '16px',
                fontSize: '13px',
                fontWeight: 600,
                padding: '12px 20px',
              },
              success: { iconTheme: { primary: 'var(--accent-emerald)', secondary: '#fff' } },
              error: { iconTheme: { primary: 'var(--accent-rose)', secondary: '#fff' } },
            }}
          />
        </CartProvider>
      </AuthProvider>
    </Router>
  );
}