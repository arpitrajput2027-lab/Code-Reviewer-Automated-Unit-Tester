import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Login from "./pages/Login.jsx";
import Callback from "./pages/Callback.jsx";
import RepoPicker from "./pages/RepoPicker.jsx";
import AnalysisDashboard from "./pages/AnalysisDashboard.jsx";
import ChatWithRepo from "./pages/ChatWithRepo.jsx";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/callback" element={<Callback />} />
        <Route path="/repos" element={<RepoPicker />} />
        <Route path="/analysis/:jobId" element={<AnalysisDashboard />} />
        <Route path="/chat/:jobId" element={<ChatWithRepo />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
