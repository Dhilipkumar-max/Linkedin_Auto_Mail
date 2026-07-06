import codecs
import os

with codecs.open('.env', 'r', 'utf-8', errors='ignore') as f:
    lines = f.readlines()

cleaned_lines = []
for line in lines:
    if 'SCRAPER' in line.replace('\x00', '').replace(' ', ''):
        continue
    if '\x00' in line:
        line = line.replace('\x00', '')
    
    cleaned = line.rstrip('\n').rstrip('\r')
    if cleaned or (cleaned_lines and cleaned_lines[-1]):
        cleaned_lines.append(cleaned)

while cleaned_lines and not cleaned_lines[-1].strip():
    cleaned_lines.pop()

cleaned_lines.append('')
cleaned_lines.append('SCRAPER_API_KEY="66d6e185a341f3cbe3d2a6b1a77d403b"')
cleaned_lines.append('SCRAPER_BASE_URL="https://api.scraperapi.com"')

with open('.env', 'w', encoding='utf-8') as f:
    f.write('\n'.join(cleaned_lines) + '\n')

print("Updated .env successfully.")
