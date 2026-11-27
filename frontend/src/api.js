// Small wrapper around the VisionGuard backend API.

async function request(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body.detail) message = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* response was not JSON */
    }
    throw new Error(message);
  }
  return response.json();
}

export const api = {
  health: () => request("/api/health"),
  categories: () => request("/api/categories"),
  dashboard: () => request("/api/dashboard"),
  inspections: (params = {}) => {
    const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
    return request(`/api/inspections${query ? `?${query}` : ""}`);
  },
  inspection: (id) => request(`/api/inspections/${id}`),
  inspect: (file, category) => {
    const form = new FormData();
    form.append("image", file);
    form.append("category", category);
    return request("/api/inspections", { method: "POST", body: form });
  },
  emailReport: (id, email) =>
    request(`/api/inspections/${id}/email`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    }),
  reportUrl: (id) => `/api/inspections/${id}/report`,
  imageUrl: (name) => (name ? `/images/${name}` : null),
};

export const CATEGORY_NAMES = {
  bottle: "Bottle",
  cable: "Cable",
  capsule: "Capsule",
  carpet: "Carpet",
  grid: "Grid",
  hazelnut: "Hazelnut",
  leather: "Leather",
  metal_nut: "Metal Nut",
  pill: "Pill",
  screw: "Screw",
  tile: "Tile",
  toothbrush: "Toothbrush",
  transistor: "Transistor",
  wood: "Wood",
  zipper: "Zipper",
};

export const categoryName = (id) => CATEGORY_NAMES[id] ?? id;

export const formatDate = (iso) =>
  iso ? new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "-";
