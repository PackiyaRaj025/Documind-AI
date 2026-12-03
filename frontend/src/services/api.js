import axios from "axios";

// One shared Axios instance. Every API call in the app goes through this.
// The URL can be changed with VITE_API_URL in frontend/.env if needed.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api",
});

// GET /api/documents -> [{ doc_id, filename, pages, chunks, status, uploaded_at }]
export const getDocuments = () => api.get("/documents").then((res) => res.data);

// POST /api/upload (form field "files") -> { results: [{ filename, success, error, document }] }
export const uploadFiles = (files, onProgress) => {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  return api
    .post("/upload", formData, {
      onUploadProgress: (event) => {
        if (onProgress && event.total) onProgress(Math.round((event.loaded * 100) / event.total));
      },
    })
    .then((res) => res.data);
};

// DELETE /api/documents/{doc_id}
export const deleteDocument = (docId) => api.delete(`/documents/${docId}`);

// POST /api/documents/{doc_id}/summarize -> { doc_id, summary }
export const summarizeDocument = (docId) =>
  api.post(`/documents/${docId}/summarize`).then((res) => res.data);

// POST /api/chat { question, history } -> { answer, sources: [{filename, page, snippet}], found_context }
export const askQuestion = (question, history) =>
  api.post("/chat", { question, history }).then((res) => res.data);

// Turn any Axios error into a short message a user can understand.
export function getErrorMessage(error) {
  if (!error.response) {
    return "Cannot reach the backend. Is the server running on http://localhost:8000 ?";
  }
  const detail = error.response.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg; // validation errors
  return `Something went wrong (error ${error.response.status}).`;
}

export default api;
