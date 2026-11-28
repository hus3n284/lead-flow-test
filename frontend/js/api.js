// All data calls go through this file.
// MOCK = true  -> uses mock_data.js, no server needed.
// MOCK = false -> calls the real FastAPI backend.
const API = {
  MOCK: true,
  BASE_URL: "http://localhost:8000/api",

  // ---------- helpers ----------
  getToken() { return localStorage.getItem("token"); },
  isLoggedIn() { return !!this.getToken(); },
  logout() { localStorage.removeItem("token"); window.location.href = "index.html"; },
  requireLogin() { if (!this.isLoggedIn()) window.location.href = "index.html"; },

  _delay(data, ms = 300) {
    return new Promise(resolve => setTimeout(() => resolve(structuredClone(data)), ms));
  },

  _load(key, fallback) {
    const raw = localStorage.getItem("mock_" + key);
    return raw ? JSON.parse(raw) : structuredClone(fallback);
  },
  _save(key, value) { localStorage.setItem("mock_" + key, JSON.stringify(value)); },

  async _request(path, method = "GET", body = null) {
    const headers = { "Content-Type": "application/json" };
    if (this.getToken()) headers["Authorization"] = "Bearer " + this.getToken();

    let res;
    try {
      res = await fetch(this.BASE_URL + path, {
        method, headers, body: body ? JSON.stringify(body) : null
      });
    } catch (err) {
      throw new Error("Cannot reach the server. Is the backend running?");
    }

    // 401 on a normal page = expired token. On login/register it just means wrong details.
    if (res.status === 401 && !path.startsWith("/auth/")) {
      this.logout();
      throw new Error("Session expired. Please log in again.");
    }

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      let message = "Request failed";
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail) && data.detail.length) {
        // Validation errors: show the first problem in plain words
        message = data.detail[0].msg.replace(/^Value error, /, "");
      }
      throw new Error(message);
    }
    return data;
  },

  // ---------- auth ----------
  async login(email, password) {
    if (this.MOCK) {
      if (!email || !password) throw new Error("Email and password are required");
      localStorage.setItem("token", "mock-token");
      return this._delay({ access_token: "mock-token" });
    }
    const data = await this._request("/auth/login", "POST", { email, password });
    localStorage.setItem("token", data.access_token);
    return data;
  },

  async register(name, email, password) {
    if (this.MOCK) {
      if (!name || !email || password.length < 6)
        throw new Error("Fill all fields (password min 6 characters)");
      return this._delay({ message: "registered" });
    }
    return this._request("/auth/register", "POST", { name, email, password });
  },

  // ---------- discovery ----------
  async discover(industry, location, profileId) {
    if (this.MOCK) {
      let results = MOCK_BUSINESSES.filter(b =>
        b.category.includes(industry.toLowerCase()) &&
        b.city.toLowerCase() === location.toLowerCase());
      results.sort((a, b) => b.score - a.score);
      return this._delay(results, 700);
    }
    const q = new URLSearchParams({ industry, location });
    if (profileId) q.append("profile_id", profileId);
    return this._request("/discover?" + q.toString());
  },

  // ---------- leads ----------
  async saveLead(business) {
    if (this.MOCK) {
      const leads = this._load("leads", MOCK_LEADS);
      if (leads.some(l => l.business.id === business.id))
        throw new Error("Already saved");
      leads.push({ id: Date.now(), business, status: "NEW", score: business.score, notes: [] });
      this._save("leads", leads);
      return this._delay({ message: "saved" });
    }
    return this._request("/leads", "POST", { business_id: business.id });
  },

  async getLeads(filters = {}) {
    if (this.MOCK) {
      let leads = this._load("leads", MOCK_LEADS);
      if (filters.status) leads = leads.filter(l => l.status === filters.status);
      if (filters.minScore) leads = leads.filter(l => l.score >= Number(filters.minScore));
      if (filters.search)
        leads = leads.filter(l => l.business.name.toLowerCase().includes(filters.search.toLowerCase()));
      leads.sort((a, b) => b.score - a.score);
      return this._delay(leads);
    }
    const q = new URLSearchParams(filters).toString();
    return this._request("/leads?" + q);
  },

  async updateLeadStatus(id, status) {
    if (this.MOCK) {
      const leads = this._load("leads", MOCK_LEADS);
      leads.find(l => l.id === id).status = status;
      this._save("leads", leads);
      return this._delay({ message: "updated" }, 100);
    }
    return this._request(`/leads/${id}/status`, "PATCH", { status });
  },

  async addNote(id, text, followUpDate) {
    if (this.MOCK) {
      const leads = this._load("leads", MOCK_LEADS);
      leads.find(l => l.id === id).notes.push({ text, follow_up_date: followUpDate || null });
      this._save("leads", leads);
      return this._delay({ message: "added" }, 100);
    }
    return this._request(`/leads/${id}/notes`, "POST", { text, follow_up_date: followUpDate || null });
  },

  // ---------- profiles ----------
  async getProfiles() {
    if (this.MOCK) return this._delay(this._load("profiles", MOCK_PROFILES));
    return this._request("/profiles");
  },

  async saveProfile(profile) {
    if (this.MOCK) {
      const profiles = this._load("profiles", MOCK_PROFILES);
      profile.id = Date.now();
      profiles.push(profile);
      this._save("profiles", profiles);
      return this._delay(profile);
    }
    return this._request("/profiles", "POST", profile);
  },

  // ---------- analytics ----------
  async getStats() {
    if (this.MOCK) {
      const leads = this._load("leads", MOCK_LEADS);
      const count = (key) => leads.reduce((acc, l) => {
        const k = key(l); acc[k] = (acc[k] || 0) + 1; return acc;
      }, {});
      const converted = leads.filter(l => l.status === "CONVERTED").length;
      return this._delay({
        total: leads.length,
        by_status: count(l => l.status),
        by_category: count(l => l.business.category),
        by_city: count(l => l.business.city),
        conversion_rate: leads.length ? Math.round(converted / leads.length * 100) : 0
      });
    }
    return this._request("/analytics/stats");
  }
};