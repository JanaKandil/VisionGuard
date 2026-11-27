import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Loader2, Mail } from "lucide-react";
import { api } from "../api.js";
import { ErrorBox, PageHeader } from "../components.jsx";
import InspectionResult from "../InspectionResult.jsx";

function EmailForm({ id }) {
  const [email, setEmail] = useState("");
  const [state, setState] = useState({ sending: false, message: "", error: "" });

  const send = async (event) => {
    event.preventDefault();
    setState({ sending: true, message: "", error: "" });
    try {
      const result = await api.emailReport(id, email);
      setState({ sending: false, message: `Report sent to ${result.sent_to}`, error: "" });
    } catch (err) {
      setState({ sending: false, message: "", error: err.message });
    }
  };

  return (
    <form className="email-form" onSubmit={send}>
      <input type="email" placeholder="name@company.com" value={email} onChange={(e) => setEmail(e.target.value)} required />
      <button className="button secondary" disabled={state.sending}>
        {state.sending ? <Loader2 size={16} className="spin" /> : <Mail size={16} />} Email report
      </button>
      {state.message && <span className="ok-text">{state.message}</span>}
      {state.error && <span className="error-text">{state.error}</span>}
    </form>
  );
}

export default function InspectionDetail() {
  const { id } = useParams();
  const [inspection, setInspection] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.inspection(id).then(setInspection).catch((err) => setError(err.message));
  }, [id]);

  return (
    <>
      <PageHeader title={inspection ? `Inspection ${inspection.code}` : "Inspection"}>
        <Link className="button ghost" to="/history">
          <ArrowLeft size={16} /> Back to history
        </Link>
      </PageHeader>
      <ErrorBox message={error} />
      {inspection && (
        <InspectionResult inspection={inspection}>
          <EmailForm id={inspection.id} />
        </InspectionResult>
      )}
    </>
  );
}
