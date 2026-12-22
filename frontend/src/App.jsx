import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import EmergencyButton from "./components/EmergencyButton.jsx";
import Home from "./pages/Home.jsx";
import Login from "./pages/Login.jsx";
import Registration from "./pages/Registration.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import EmergencyAssistance from "./pages/EmergencyAssistance.jsx";
import HospitalFinder from "./pages/HospitalFinder.jsx";
import WomenSafety from "./pages/WomenSafety.jsx";
import ElderlyAssistance from "./pages/ElderlyAssistance.jsx";
import EmergencyContacts from "./pages/EmergencyContacts.jsx";
import EmergencyHistory from "./pages/EmergencyHistory.jsx";
import Profile from "./pages/Profile.jsx";
import About from "./pages/About.jsx";
import AssistantChat from "./pages/AssistantChat.jsx";
import AdminGuard from "./components/admin/AdminGuard.jsx";
import { lazy, Suspense, useEffect } from "react";
import { setAuthToken } from "./services/api.js";

const AdminLogin = lazy(() => import("./pages/AdminLogin.jsx"));
const AdminDashboard = lazy(() => import("./pages/AdminDashboard.jsx"));
const AdminUsers = lazy(() => import("./pages/AdminUsers.jsx"));
const AdminUserDetails = lazy(() => import("./pages/AdminUserDetails.jsx"));
const AdminLoginActivity = lazy(() => import("./pages/AdminLoginActivity.jsx"));
const AdminEmergencyReports = lazy(() => import("./pages/AdminEmergencyReports.jsx"));
const AdminAnalytics = lazy(() => import("./pages/AdminAnalytics.jsx"));
const AdminPageFallback = <main className="admin-loading" role="status">Loading admin page...</main>;

export default function App() {
  useEffect(() => {
    setAuthToken(sessionStorage.getItem("safelife_admin_token") || localStorage.getItem("safelife_token"));
  }, []);

  return (
    <BrowserRouter>
      <Navbar />
      <EmergencyButton />
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="/home" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Registration />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/emergency" element={<EmergencyAssistance />} />
        <Route path="/hospitals" element={<HospitalFinder />} />
        <Route path="/women-safety" element={<WomenSafety />} />
        <Route path="/elderly" element={<ElderlyAssistance />} />
        <Route path="/contacts" element={<EmergencyContacts />} />
        <Route path="/history" element={<EmergencyHistory />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/about" element={<About />} />
        <Route path="/assistant-chat" element={<AssistantChat />} />
        <Route path="/health-chat" element={<AssistantChat purpose="health" />} />
        <Route path="/admin/login" element={<Suspense fallback={AdminPageFallback}><AdminLogin /></Suspense>} />
        <Route path="/admin" element={<AdminGuard />}>
          <Route index element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard" element={<Suspense fallback={AdminPageFallback}><AdminDashboard /></Suspense>} />
          <Route path="users" element={<Suspense fallback={AdminPageFallback}><AdminUsers /></Suspense>} />
          <Route path="users/:userId" element={<Suspense fallback={AdminPageFallback}><AdminUserDetails /></Suspense>} />
          <Route path="login-activity" element={<Suspense fallback={AdminPageFallback}><AdminLoginActivity /></Suspense>} />
          <Route path="emergencies" element={<Suspense fallback={AdminPageFallback}><AdminEmergencyReports /></Suspense>} />
          <Route path="analytics" element={<Suspense fallback={AdminPageFallback}><AdminAnalytics /></Suspense>} />
        </Route>
        <Route path="/road-accident" element={<EmergencyAssistance defaultCategory="road_accident" />} />
        <Route path="/medical" element={<EmergencyAssistance defaultCategory="medical" />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
