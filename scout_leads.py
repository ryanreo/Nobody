import os
import csv
import json
import time
import logging
import googlemaps
from dotenv import load_dotenv
import google.generativeai as genai
from supabase import create_client, Client

# Set up basic logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

# Load environment variables
load_dotenv()

# Configuration
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

def initialize_clients():
    """Initializes and returns the necessary API clients."""
    if not GOOGLE_MAPS_API_KEY:
        logging.error("GOOGLE_MAPS_API_KEY is missing from .env file.")
        exit(1)
        
    if not GEMINI_API_KEY:
        logging.error("GEMINI_API_KEY is missing from .env file.")
        exit(1)

    # Initialize Google Maps client
    gmaps = googlemaps.Client(key=GOOGLE_MAPS_API_KEY)

    # Initialize Gemini client
    genai.configure(api_key=GEMINI_API_KEY)
    # gemini-2.5-flash is extremely fast, cost-effective, and supports JSON output
    model = genai.GenerativeModel('gemini-2.5-flash')

    # Initialize Supabase client (Optional)
    supabase_client: Client | None = None
    if SUPABASE_URL and SUPABASE_KEY:
        try:
            supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
            logging.info("Supabase client initialized successfully.")
        except Exception as e:
            logging.warning(f"Could not initialize Supabase client: {e}")
    else:
        logging.info("Supabase credentials not found. Supabase integration is disabled.")
        
    return gmaps, model, supabase_client

def search_businesses(gmaps_client, query: str) -> list:
    """Search for businesses using Google Maps API and filter those without a website."""
    logging.info(f"Searching Google Maps for: '{query}'...")
    businesses = []
    
    try:
        # Perform text search
        places_result = gmaps_client.places(query=query)
        results = places_result.get('results', [])
        logging.info(f"Found {len(results)} total places matching the query. Filtering for missing websites...")
        
        for place in results:
            place_id = place.get('place_id')
            
            try:
                # Get specific place details to check the 'website' field
                details_response = gmaps_client.place(
                    place_id=place_id, 
                    fields=['name', 'type', 'formatted_address', 'rating', 'website', 'url', 'formatted_phone_number']
                )
                details = details_response.get('result', {})
                
                # Filter out businesses that already have a website
                if not details.get('website'):
                    category = details.get('type', ['Local Business'])[0].replace('_', ' ').title()
                    businesses.append({
                        'name': details.get('name', 'Unknown'),
                        'category': category,
                        'address': details.get('formatted_address', 'Unknown Location'),
                        'phone': details.get('formatted_phone_number', 'N/A'),
                        'rating': details.get('rating', 'N/A'),
                        'url': details.get('url', 'N/A')
                    })
            except Exception as detail_err:
                logging.warning(f"Could not fetch details for place_id {place_id}: {detail_err}")
                
            # Sleep slightly to respect Google Maps API rate limits
            time.sleep(0.1)
            
    except Exception as e:
        logging.error(f"Error fetching data from Google Maps API: {e}")
    
    logging.info(f"Identified {len(businesses)} viable leads without a website.")
    return businesses

def generate_website_proposal(model, business: dict) -> dict:
    """Generate a custom website proposal using the Gemini API."""
    logging.info(f"Generating AI strategy proposal for '{business['name']}'...")
    
    prompt = f"""
    You are an expert web development strategist specializing in the Kenyan market, specifically Nairobi and Ruaka.
    Create a highly customized website proposal for the following local business:
    
    Business Name: {business['name']}
    Category: {business['category']}
    
    Return a strictly valid JSON response with the following structure:
    {{
        "ai_description": "A 2-3 sentence pitch on why this specific business needs a site (e.g., 'A digital booking system for your Ruaka gym will reduce front-desk friction and allow 24/7 sign-ups').",
        "recommended_pages": ["Page 1", "Page 2", "Page 3", "Page 4", "Page 5"],
        "tech_stack": "A recommendation based on high performance (e.g., Next.js + Supabase for the backend)."
    }}
    
    IMPORTANT 'LOCAL FIRST' GUIDELINES FOR RECOMMENDED PAGES:
    Focus on what works for Kenyan consumers. The recommended pages/features should include big wins like:
    - WhatsApp Direct Link / Floating Action Button
    - Google Maps Integration (Clear location)
    - Service Catalog / Price Menu
    - Testimonials/Social Proof (Google reviews integration)
    - Mobile-Optimized Gallery
    """
    
    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
            )
        )
        proposal = json.loads(response.text)
        return proposal
    except Exception as e:
        logging.error(f"Failed to generate proposal for {business['name']}: {e}")
        return {
            "ai_description": "Error generating strategy.",
            "recommended_pages": [],
            "tech_stack": "Next.js + Tailwind CSS"
        }

def export_to_csv(data: list, filename: str = "leads.csv"):
    """Export the processed leads to a CSV file."""
    if not data:
        logging.warning("No data to export.")
        return
        
    keys = data[0].keys()
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            dict_writer = csv.DictWriter(f, fieldnames=keys)
            dict_writer.writeheader()
            dict_writer.writerows(data)
        logging.info(f"Successfully exported data to '{filename}'")
    except Exception as e:
        logging.error(f"Failed to write to CSV: {e}")

def upsert_to_supabase(supabase_client, data: list, table_name: str = "leads"):
    """Upsert generated leads into a Supabase table."""
    if not supabase_client:
        return
        
    logging.info(f"Attempting to upsert {len(data)} records to Supabase table '{table_name}'...")
    try:
        for item in data:
            # Upsert into supabase. Assumes your 'leads' table handles duplicate entries appropriately.
            supabase_client.table(table_name).upsert(item).execute()
        logging.info("Successfully upserted data to Supabase.")
    except Exception as e:
        logging.error(f"Error upserting to Supabase: {e}")
        logging.error("Note: Make sure your Supabase table exists and columns match the data keys.")

def main():
    print("="*50)
    print(" Local Business Scouting & AI Strategy Generator ")
    print("="*50)
    
    gmaps, gemini_model, supabase_client = initialize_clients()
    
    query = input("\nEnter search query (e.g., 'Gyms in Ruaka', 'Restaurants in Nairobi'): ")
    if not query.strip():
        logging.error("Search query cannot be empty.")
        return
        
    businesses = search_businesses(gmaps, query)
    
    if not businesses:
        print("\nNo viable leads found for this query.")
        return
        
    final_leads = []
    print(f"\nProcessing AI Proposals for {len(businesses)} businesses...\n")
    
    for biz in businesses:
        proposal = generate_website_proposal(gemini_model, biz)
        
        # Merge basic business data with the AI-generated proposal
        lead = {
            "Business Name": biz["name"],
            "Category": biz["category"],
            "Phone Number": biz["phone"],
            "Address": biz["address"],
            "Rating": biz["rating"],
            "Google Maps Link": biz["url"],
            "Website Proposal Pitch": proposal.get("ai_description", ""),
            "Recommended Pages": ", ".join(proposal.get("recommended_pages", [])),
            "Recommended Tech Stack": proposal.get("tech_stack", "")
        }
        final_leads.append(lead)
        
        # Pause to respect Gemini API rate limits
        time.sleep(2)
        
    print("\n" + "="*50)
    print(" Processing Complete. Saving Data... ")
    print("="*50)
    
    export_to_csv(final_leads)
    upsert_to_supabase(supabase_client, final_leads)
    
    print("\nDone! You can now review your generated leads in 'leads.csv'.")

if __name__ == "__main__":
    main()
