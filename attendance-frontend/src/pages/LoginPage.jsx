import { useState } from "react";
import { useEmployee } from "../context/EmployeeContext";
import { User, Mail, KeyRound, ArrowLeft, ShieldCheck } from "lucide-react";

const DJANGO_URL = import.meta.env.VITE_DJANGO_URL || "http://localhost:8000";

export default function LoginPage() {
  const { setEmployeeDirect, employee } = useEmployee();
  const [step, setStep] = useState("code"); // code | otp
  const [employeeCode, setEmployeeCode] = useState("");
  const [otp, setOtp] = useState("");
  const [maskedEmail, setMaskedEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleRequestOTP = async () => {
    const code = employeeCode.trim().toUpperCase();
    if (!code) return;

    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${DJANGO_URL}/api/public/auth/request-otp/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ employee_code: code }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed");
      setMaskedEmail(data.email);
      setStep("otp");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOTP = async () => {
    if (!otp.trim()) return;

    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${DJANGO_URL}/api/public/auth/verify-otp/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          employee_code: employeeCode.trim().toUpperCase(),
          code: otp.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Invalid code");
      setEmployeeDirect(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter") {
      step === "code" ? handleRequestOTP() : handleVerifyOTP();
    }
  };

  return (
    <div className="flex h-screen w-screen items-center justify-center bg-slate-950">
      <div className="w-full max-w-sm rounded-xl border border-slate-800 bg-slate-900 p-8 shadow-xl">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-xl bg-indigo-600 text-white">
            {step === "code" ? <User size={28} /> : <ShieldCheck size={28} />}
          </div>
          <h1 className="text-xl font-bold text-slate-100">HR Management</h1>
          <p className="mt-1 text-sm text-slate-400">
            {step === "code" ? "Enter your employee code" : "Enter verification code"}
          </p>
        </div>

        {step === "code" ? (
          <>
            <div className="relative mb-4">
              <User size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
              <input
                type="text"
                value={employeeCode}
                onChange={(e) => setEmployeeCode(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="e.g. EMP001"
                className="w-full rounded-lg border border-slate-700 bg-slate-800 py-3 pl-9 pr-3 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-indigo-500 transition"
              />
            </div>

            {error && <p className="mb-3 text-xs text-red-400">{error}</p>}

            <button
              onClick={handleRequestOTP}
              disabled={!employeeCode.trim() || loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-3 text-sm font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
            >
              <Mail size={16} />
              {loading ? "Sending..." : "Send Verification Code"}
            </button>

            <p className="mt-4 text-center text-xs text-slate-600">
              Try: ADM001, MGR001, or EMP001
            </p>
          </>
        ) : (
          <>
            <div className="mb-2 flex items-center gap-2 text-xs text-slate-400">
              <button onClick={() => setStep("code")} className="hover:text-slate-200 transition">
                <ArrowLeft size={14} />
              </button>
              <span>Code sent to <strong className="text-slate-300">{maskedEmail}</strong></span>
            </div>

            <div className="relative mb-4">
              <KeyRound size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
              <input
                type="text"
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))}
                onKeyDown={handleKeyDown}
                placeholder="000000"
                maxLength={6}
                className="w-full rounded-lg border border-slate-700 bg-slate-800 py-3 pl-9 pr-3 text-center text-lg tracking-[0.3em] text-slate-100 placeholder-slate-500 outline-none focus:border-indigo-500 transition"
              />
            </div>

            {error && <p className="mb-3 text-xs text-red-400">{error}</p>}

            <button
              onClick={handleVerifyOTP}
              disabled={otp.length < 6 || loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-3 text-sm font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
            >
              <ShieldCheck size={16} />
              {loading ? "Verifying..." : "Verify & Sign In"}
            </button>

            <p className="mt-4 text-center text-xs text-slate-600">
              Code expires in 5 minutes.
            </p>
          </>
        )}
      </div>
    </div>
  );
}
