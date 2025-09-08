import gradio as gr
import requests
from datetime import datetime, timedelta
import math
from dateutil import parser
from PIL import Image, ImageDraw, ImageFont
import os

# NASA API key (get a free one from https://api.nasa.gov/)
NASA_API_KEY = os.environ.get("NASA_API_KEY", "DEMO_KEY")

def get_nasa_apod(date=None):
    """Get NASA Astronomy Picture of the Day"""
    try:
        url = "https://api.nasa.gov/planetary/apod"
        params = {"api_key": NASA_API_KEY}
        if date:
            params["date"] = date
            
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"API returned status code {response.status_code}"}
    except Exception as e:
        return {"error": f"Failed to get APOD: {str(e)}"}

def get_asteroid_data(start_date, end_date):
    """Get near-Earth asteroid data from NASA"""
    try:
        url = "https://api.nasa.gov/neo/rest/v1/feed"
        params = {
            "start_date": start_date,
            "end_date": end_date,
            "api_key": NASA_API_KEY
        }
        
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data.get('near_earth_objects', {})
        else:
            return {"error": f"API returned status code {response.status_code}"}
    except Exception as e:
        return {"error": f"Failed to get asteroid data: {str(e)}"}

def get_mars_photos(rover="curiosity", sol=1000):
    """Get Mars photos from NASA API"""
    try:
        url = f"https://api.nasa.gov/mars-photos/api/v1/rovers/{rover}/photos"
        params = {
            "sol": sol,
            "api_key": NASA_API_KEY
        }
        
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"API returned status code {response.status_code}"}
    except Exception as e:
        return {"error": f"Failed to get Mars photos: {str(e)}"}

def calculate_moon_phase(date):
    """Calculate the moon phase for a given date"""
    # Simplified calculation (not astronomically precise but good for demo)
    year = date.year
    month = date.month
    day = date.day
    
    if month < 3:
        year -= 1
        month += 12
    
    month += 1
    c = 365.25 * year
    e = 30.6 * month
    jd = c + e + day - 694039.09
    jd /= 29.5305882
    b = jd % 1
    b = round(b * 8)
    
    if b >= 8:
        b = 0
        
    phases = [
        "New Moon", 
        "Waxing Crescent", 
        "First Quarter", 
        "Waxing Gibbous", 
        "Full Moon", 
        "Waning Gibbous", 
        "Last Quarter", 
        "Waning Crescent"
    ]
    
    return phases[b]

def create_sky_map(lat, lng, date_str):
    """Create a simple sky map visualization"""
    try:
        # Create a blank image
        img = Image.new('RGB', (500, 400), color='navy')
        draw = ImageDraw.Draw(img)
        
        # Draw stars
        for _ in range(100):
            x = int(500 * (0.1 + 0.8 * (_ % 10) / 10))
            y = int(400 * (0.1 + 0.8 * (_ // 10) / 10))
            size = 1 + (_ % 3)
            brightness = 150 + (_ % 105)
            draw.ellipse([x, y, x+size, y+size], fill=(brightness, brightness, brightness))
        
        # Draw constellations (simplified)
        constellations = [
            [(100, 100), (150, 120), (200, 100)],  # Orion's belt
            [(300, 200), (350, 180), (400, 200), (350, 220)],  # Big dipper part
            [(200, 300), (250, 280), (300, 300)]  # Another constellation
        ]
        
        for constellation in constellations:
            for i in range(len(constellation)-1):
                x1, y1 = constellation[i]
                x2, y2 = constellation[i+1]
                draw.line([x1, y1, x2, y2], fill='white', width=2)
        
        # Add text
        try:
            font = ImageFont.load_default()
            if hasattr(ImageFont, "truetype"):
                try:
                    font = ImageFont.truetype("arial.ttf", 16)
                except:
                    pass
        except:
            font = ImageFont.load_default()
            
        draw.text((10, 10), f"Sky Map for Latitude: {lat}, Longitude: {lng}", fill='white', font=font)
        draw.text((10, 30), f"Date: {date_str}", fill='white', font=font)
        
        # Add moon phase
        date_obj = parser.parse(date_str).date() if isinstance(date_str, str) else date_str
        moon_phase = calculate_moon_phase(date_obj)
        draw.text((10, 350), f"Moon Phase: {moon_phase}", fill=(220, 220, 220), font=font)
        
        return img
    except Exception as e:
        # Return a simple image if something goes wrong
        img = Image.new('RGB', (500, 400), color='navy')
        draw = ImageDraw.Draw(img)
        draw.text((10, 10), "Sky Map Unavailable", fill='white')
        draw.text((10, 30), f"Error: {str(e)}", fill='white')
        return img

def get_cosmic_events(lat, lng, start_date, end_date):
    """Get cosmic events for a location and date range"""
    try:
        # Validate inputs
        if not lat or not lng:
            return "Please enter both latitude and longitude", None, None, None
        
        try:
            lat_num = float(lat)
            lng_num = float(lng)
            if not (-90 <= lat_num <= 90) or not (-180 <= lng_num <= 180):
                return "Latitude must be between -90 and 90, Longitude between -180 and 180", None, None, None
        except ValueError:
            return "Please enter valid numbers for latitude and longitude", None, None, None
        
        try:
            start = parser.parse(start_date).date()
            end = parser.parse(end_date).date()
            
            if start > end:
                return "Start date must be before end date", None, None, None
                
            if (end - start).days > 365:
                return "Date range cannot exceed one year", None, None, None
        except:
            return "Invalid date format. Please use YYYY-MM-DD", None, None, None
        
        # Get NASA APOD for the start date
        apod_data = get_nasa_apod(start_date)
        
        # Get asteroid data
        asteroid_data = get_asteroid_data(start_date, end_date)
        
        # Generate events list
        events = []
        current_date = start
        
        while current_date <= end:
            # Add sunrise/sunset events (simplified calculation)
            events.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "type": "sunrise",
                "name": "Sunrise",
                "time": "06:00",  # Simplified
                "description": "The daily appearance of the sun above the horizon.",
            })
            
            events.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "type": "sunset",
                "name": "Sunset",
                "time": "18:00",  # Simplified
                "description": "The daily disappearance of the sun below the horizon.",
            })
            
            # Add moon phase event
            moon_phase = calculate_moon_phase(current_date)
            events.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "type": "moon_phase",
                "name": f"Moon Phase: {moon_phase}",
                "time": "All night",
                "description": f"The moon is {moon_phase} on this date.",
            })
            
            # Add special events on specific dates (simulated)
            if current_date.day == 1:  # First of each month
                events.append({
                    "date": current_date.strftime("%Y-%m-%d"),
                    "type": "special",
                    "name": "Monthly Sky Watch",
                    "time": "20:00",
                    "description": "Best night for stargazing this month.",
                })
            
            current_date += timedelta(days=1)
        
        # Add asteroid events if available
        if "error" not in asteroid_data:
            for date_str, asteroids in asteroid_data.items():
                for asteroid in asteroids[:3]:  # Show only first 3 asteroids per day
                    name = asteroid.get("name", "Unknown Asteroid")
                    events.append({
                        "date": date_str,
                        "type": "asteroid",
                        "name": f"Asteroid: {name}",
                        "time": "N/A",
                        "description": f"Asteroid passing near Earth. Diameter: {asteroid.get('estimated_diameter', {}).get('meters', {}).get('estimated_diameter_max', 0):.1f}m",
                    })
        
        # Format output
        event_text = f"Astronomical Events for Latitude: {lat}, Longitude: {lng}\n"
        event_text += f"From {start_date} to {end_date}\n\n"
        
        current_date = ""
        for event in events:
            if event['date'] != current_date:
                current_date = event['date']
                event_text += f"\n📅 {current_date}\n"
            
            event_text += f"  • {event['time']} - {event['name']}\n"
            event_text += f"    {event['description']}\n\n"
        
        # Create APOD HTML
        apod_html = ""
        if "error" not in apod_data and "url" in apod_data:
            apod_html = f"""
            <div style="border: 1px solid #ccc; padding: 15px; border-radius: 10px; margin-top: 20px;">
                <h3>🌌 NASA Astronomy Picture of the Day ({apod_data.get('date', 'Today')})</h3>
                <h4>{apod_data.get('title', '')}</h4>
                <img src="{apod_data['url']}" style="max-width: 100%; border-radius: 5px;">
                <p>{apod_data.get('explanation', '')[:300]}...</p>
            </div>
            """
        elif "error" in apod_data:
            apod_html = f"<p>Error loading APOD: {apod_data['error']}</p>"
        
        # Create sky map
        sky_map = create_sky_map(lat, lng, start_date)
        
        # Get Mars photos
        mars_data = get_mars_photos(sol=1000)  # Fixed sol for demo
        mars_html = ""
        if "error" not in mars_data and "photos" in mars_data and len(mars_data["photos"]) > 0:
            mars_photo = mars_data["photos"][0]
            mars_html = f"""
            <div style="border: 1px solid #ccc; padding: 15px; border-radius: 10px; margin-top: 20px;">
                <h3>🔴 Mars Rover Photo (Sol {mars_photo.get('sol', '1000')})</h3>
                <img src="{mars_photo['img_src']}" style="max-width: 100%; border-radius: 5px;">
                <p>Taken by {mars_photo.get('camera', {}).get('full_name', 'Unknown camera')} on {mars_photo.get('earth_date', 'Unknown date')}</p>
            </div>
            """
        
        return event_text, apod_html, mars_html, sky_map
        
    except Exception as e:
        return f"Error: {str(e)}", None, None, None

# Gradio UI
with gr.Blocks(title="Cosmic Calendar", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🌌 Cosmic Calendar")
    gr.Markdown("Discover astronomical events using NASA APIs")
    
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 📍 Location Settings")
            lat = gr.Textbox(label="Latitude", value="40.7128", placeholder="e.g., 40.7128 (New York)")
            lng = gr.Textbox(label="Longitude", value="-74.0060", placeholder="e.g., -74.0060 (New York)")
            
            gr.Markdown("### 📅 Date Range")
            start_date = gr.Textbox(label="Start Date (YYYY-MM-DD)", value=datetime.now().strftime("%Y-%m-%d"))
            end_date = gr.Textbox(
                label="End Date (YYYY-MM-DD)", 
                value=(datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
            )
            
            submit_btn = gr.Button("Get Cosmic Events", variant="primary")
            
            gr.Markdown("""
            ### ℹ️ How to Use
            1. Enter latitude and longitude (e.g., New York: 40.7128, -74.0060)
            2. Select a date range (up to 1 year)
            3. Click "Get Cosmic Events"
            4. View results below
            
            **Tip**: You can find coordinates for any city using Google Maps.
            """)
        
        with gr.Column(scale=2):
            output_text = gr.Textbox(label="Astronomical Events", lines=15)
            apod_output = gr.HTML()
            mars_output = gr.HTML()
            sky_map_output = gr.Image(label="Sky Map", interactive=False)
    
    submit_btn.click(
        fn=get_cosmic_events,
        inputs=[lat, lng, start_date, end_date],
        outputs=[output_text, apod_output, mars_output, sky_map_output]
    )
    
    # Examples
    gr.Markdown("### 🌍 Example Coordinates")
    gr.Examples(
        examples=[
            ["40.7128", "-74.0060", "2023-10-01", "2023-10-07"],  # New York
            ["51.5074", "-0.1278", "2023-10-01", "2023-10-07"],   # London
            ["35.6895", "139.6917", "2023-10-01", "2023-10-07"],  # Tokyo
            ["28.6139", "77.2090", "2023-10-01", "2023-10-07"],   # New Delhi
            ["-33.8688", "151.2093", "2023-10-01", "2023-10-07"], # Sydney
        ],
        inputs=[lat, lng, start_date, end_date],
        label="Click any example to auto-fill the form"
    )
    
    # Footer
    gr.Markdown("---")
    gr.Markdown("""
    ### 📚 About
    This Cosmic Calendar uses NASA APIs to provide astronomical event information.
    
    **NASA APIs Used**:
    - APOD (Astronomy Picture of the Day)
    - NEO (Near-Earth Objects)
    - Mars Rover Photos
    
    **Note**: The demo uses NASA's demo key which has rate limits. 
    For full functionality, add your NASA API key in Hugging Face Secrets.
    """)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)