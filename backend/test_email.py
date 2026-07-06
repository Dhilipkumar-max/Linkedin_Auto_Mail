import asyncio
import logging
from app.db.session import AsyncSessionLocal
from app.services.settings import config_cache
from app.services.notifications.providers import get_email_provider
from app.services.settings import SystemSettingsService

logging.basicConfig(level=logging.INFO)

async def test_email():
    async with AsyncSessionLocal() as db:
        await config_cache.reload(db)
    
    settings = config_cache._cache
    print("SMTP Username: ", settings.get("notification.smtp.username"))
    
    provider = get_email_provider()
    
    # Try connectivity
    print("Connectivity:", await provider.check_connectivity(settings))
    
    # Send email
    html = "<h1>Test HTML</h1>"
    text = "Test Text"
    try:
        await provider.send_email(
            "dhilipkumar.240086@cse.ritchennai.edu.in",
            "Test Subject - Python Script",
            html,
            text,
            settings
        )
        print("Email Sent!")
    except Exception as e:
        print("Error sending email:", str(e))

if __name__ == "__main__":
    asyncio.run(test_email())
