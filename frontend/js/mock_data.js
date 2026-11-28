// Fake data so every page works before the backend exists.
const MOCK_BUSINESSES = [
  { id: 1, name: "Sai Palace Restaurant", category: "restaurant", city: "Nashik", phone: "+919800000001", website: null, rating: 4.1, review_count: 120, score: 92, source: "CSV" },
  { id: 2, name: "Hotel Panchavati", category: "restaurant", city: "Nashik", phone: "+919800000002", website: "panchavati.com", rating: 4.3, review_count: 340, score: 45, source: "CSV" },
  { id: 3, name: "Spice Garden", category: "restaurant", city: "Nashik", phone: "+919800000003", website: null, rating: 3.8, review_count: 85, score: 88, source: "OSM" },
  { id: 4, name: "Tadka Dhaba", category: "restaurant", city: "Nashik", phone: "+919800000004", website: null, rating: 3.5, review_count: 40, score: 74, source: "OSM" },
  { id: 5, name: "The Coffee Corner", category: "cafe", city: "Nashik", phone: "+919800000005", website: "coffeecorner.in", rating: 4.5, review_count: 210, score: 38, source: "CSV" },
  { id: 6, name: "Godavari Bhojanalaya", category: "restaurant", city: "Nashik", phone: "+919800000006", website: null, rating: 4.0, review_count: 150, score: 90, source: "CSV" },
  { id: 7, name: "Urban Bites", category: "restaurant", city: "Nashik", phone: "+919800000007", website: "urbanbites.in", rating: 4.4, review_count: 400, score: 30, source: "OSM" },
  { id: 8, name: "Mama's Kitchen", category: "restaurant", city: "Nashik", phone: "+919800000008", website: null, rating: 3.9, review_count: 60, score: 81, source: "CSV" }
];

const MOCK_LEADS = [
  { id: 1, business: MOCK_BUSINESSES[0], status: "NEW", score: 92, notes: [] },
  { id: 2, business: MOCK_BUSINESSES[2], status: "CONTACTED", score: 88,
    notes: [{ text: "Called, asked to call back Monday", follow_up_date: "2026-11-30" }] }
];

const MOCK_PROFILES = [
  {
    id: 1,
    name: "Restaurants without a website",
    criteria: [
      { rule: "no_website", weight: 40 },
      { rule: "rating_range", weight: 20, min: 3.0, max: 4.5 },
      { rule: "min_reviews", weight: 15, value: 50 },
      { rule: "category_match", weight: 25, value: "restaurant" }
    ]
  }
];

const LEAD_STATUSES = ["NEW", "CONTACTED", "INTERESTED", "CONVERTED", "LOST"];