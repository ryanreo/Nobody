# Nobody: Local Business Scout & AI Strategist

**Nobody** is a Python-based automation tool designed to identify local businesses in specific areas (like Ruaka, Nairobi, or Nakuru) that currently do not have a website. Once identified, it leverages Google Gemini AI to generate a "Local First" digital strategy and website proposal for each business, exporting the results to a CSV file for outreach.

## 🚀 Features

- **Google Maps Scouting**: Automated search for specific niches using the Google Places API.
- **Null Website Filtering**: Automatically identifies businesses that are missing a digital presence.
- **AI Strategy Generation**: Generates 2-3 sentence pitches, recommended pages, and high-performance tech stack suggestions (Next.js + Supabase) using Gemini 2.5 Flash.
- **Lead Management**: Exports all data including Business Name, Phone Number, Address, and AI Proposal to a structured CSV.
- **Supabase Integration**: Optional automated upsert of leads into a Supabase database.

## 🛠️ Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/osageder/Nobody.git
   cd Nobody
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Copy `.env.example` to `.env` and fill in your API keys.
   ```bash
   # Required
   GOOGLE_MAPS_API_KEY="your_key_here"
   GEMINI_API_KEY="your_key_here"

   # Optional
   SUPABASE_URL="your_url_here"
   SUPABASE_KEY="your_key_here"
   ```
   *Note: Ensure the **Places API** is enabled in your Google Cloud Console for the Maps key.*

## 📈 Usage

Run the script and enter your search query (e.g., "Gyms in Ruaka"):

```bash
python scout_leads.py
```

Results will be saved to `leads.csv` in the project root.

## 🏗️ Tech Stack (Recommended for Leads)

The AI generally recommends a modern, high-performance stack for these local businesses:
- **Frontend**: Next.js
- **Styling**: Tailwind CSS
- **Backend/DB**: Supabase
- **Outreach**: WhatsApp Direct Integration

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
