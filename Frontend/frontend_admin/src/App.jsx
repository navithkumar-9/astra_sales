/* eslint-disable no-unused-vars, react-hooks/exhaustive-deps, react-hooks/rules-of-hooks */
import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import './App.css';
import Layout from './components/Layout';
import ProtectedRoute, { PublicRoute } from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';

// Lazy load page components
const Login = lazy(() => import('./pages/Login'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const TeamList = lazy(() => import('./pages/TeamList'));
const CreateMember = lazy(() => import('./pages/CreateMember'));
const Settings = lazy(() => import('./pages/Settings'));
const Enquiries = lazy(() => import('./pages/Enquiries'));
const PendingEngg = lazy(() => import('./pages/PendingEngg'));
const PendingCosting = lazy(() => import('./pages/PendingCosting'));
const SalesToQuote = lazy(() => import('./pages/SalesToQuote'));
const PendingSales = lazy(() => import('./pages/PendingSales'));
const KanbanBoard = lazy(() => import('./pages/KanbanBoard'));
const OpenL1 = lazy(() => import('./pages/OpenL1'));
const Won = lazy(() => import('./pages/Won'));
const Regretted = lazy(() => import('./pages/Regretted'));
const Lost = lazy(() => import('./pages/Lost'));
const Hold = lazy(() => import('./pages/Hold'));
const QuotedOver90 = lazy(() => import('./pages/QuotedOver90'));
const BudgetaryQuote = lazy(() => import('./pages/BudgetaryQuote'));
const SalesRepPerformance = lazy(() => import('./pages/SalesRepPerformance'));

const LoadingFallback = () => (
    <div className="loading-fallback-container">
        <div className="loading-fallback-spinner"></div>
    </div>
);

function App() {
    return (
        <AuthProvider>
            <ToastProvider>
                <BrowserRouter>
                    <Suspense fallback={<LoadingFallback />}>
                        <Routes>
                            <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
                            <Route
                                path="/dashboard"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <Dashboard />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/team"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <TeamList />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/create-member"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <CreateMember />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/settings"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <Settings />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/enquiries"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <Enquiries />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pending-engg"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <PendingEngg />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pending-costing"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <PendingCosting />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/sales-to-quote"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <SalesToQuote />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pending-sales"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <PendingSales />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/kanban"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <KanbanBoard />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/quoted-90"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <QuotedOver90 />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/open-l1"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <OpenL1 />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/won"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <Won />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/regretted"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <Regretted />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/lost"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <Lost />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/hold"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <Hold />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/pipeline/budgetary-quote"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <BudgetaryQuote />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route
                                path="/sales-rep-performance"
                                element={
                                    <ProtectedRoute>
                                        <Layout>
                                            <SalesRepPerformance />
                                        </Layout>
                                    </ProtectedRoute>
                                }
                            />
                            <Route path="/" element={<Navigate to="/dashboard" replace />} />
                            <Route path="*" element={<Navigate to="/login" replace />} />
                        </Routes>
                    </Suspense>
                </BrowserRouter>
            </ToastProvider>
        </AuthProvider>
    );
}

export default App;
