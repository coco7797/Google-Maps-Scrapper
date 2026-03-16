"""
Google Maps Lead Scraper — Core Scraping Engine
Uses Playwright to automate Google Maps searches and extract business details.
"""

import asyncio
import random
import re
from urllib.parse import quote_plus, urlparse
from playwright.async_api import async_playwright


# Pool of realistic Chrome user agents for rotation
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
]


def _get_adaptive_delay(result_count: int) -> tuple[float, float]:
    """Return (min, max) delay based on how many results we've scraped so far.
    Delays grow as we scrape more to reduce detection risk."""
    if result_count < 50:
        return (2.0, 3.5)
    elif result_count < 200:
        return (3.0, 5.0)
    elif result_count < 500:
        return (4.0, 7.0)
    else:
        return (5.0, 8.0)


async def scrape_google_maps(query: str, location: str, max_results: int = 20, progress_callback=None):
    """
    Scrape Google Maps for business leads.

    Args:
        query: Business type to search (e.g., "Construction Company")
        location: Geographic area (e.g., "Ipoh, Malaysia")
        max_results: Maximum number of results to collect
        progress_callback: Optional callback(current, total, message) for progress updates

    Returns:
        List of dicts with business details.
    """
    search_term = f"{query} in {location}"
    encoded = quote_plus(search_term)
    maps_url = f"https://www.google.com/maps/search/{encoded}/"
    results = []

    def report(msg):
        if progress_callback:
            progress_callback(len(results), max_results, msg)

    async with async_playwright() as p:
        # Stealth: disable automation detection flags
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )
        # Random user agent per session
        chosen_ua = random.choice(_USER_AGENTS)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=chosen_ua,
            locale="en-US",
        )
        page = await context.new_page()

        # Stealth: override navigator.webdriver to false
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => false})")

        try:
            report("Opening Google Maps...")
            await page.goto(maps_url, wait_until="domcontentloaded", timeout=60000)
            await _random_delay(3, 5)

            # --- Handle consent/cookie dialogs ---
            try:
                for text in ["Accept all", "Accept", "Reject all", "I agree"]:
                    btn = page.locator(f"button:has-text('{text}')")
                    if await btn.count() > 0:
                        await btn.first.click()
                        await _random_delay(2, 3)
                        break
            except Exception:
                pass

            # Wait a bit for the page to settle after consent
            await _random_delay(2, 3)

            # --- Find the scrollable results panel ---
            # Google Maps uses role="feed" for the results list
            feed_selector = 'div[role="feed"]'
            
            # Try to wait for results feed
            try:
                await page.wait_for_selector(feed_selector, timeout=15000)
            except Exception:
                # Try alternative: the results might be in a different container
                report("Waiting for results to load...")
                await _random_delay(3, 4)
                
                # Check if we ended up on a single result page
                try:
                    name_el = page.locator("h1.DUwDvf, h1.fontHeadlineLarge")
                    if await name_el.count() > 0:
                        report("Found a single result page, extracting...")
                        detail = await _extract_business_detail(page, page.url)
                        if detail and detail.get("name"):
                            results.append(detail)
                        report(f"Done! Scraped {len(results)} business(es).")
                        await browser.close()
                        return results
                except Exception:
                    pass
                
                report("No results found. The page may not have loaded correctly.")
                await browser.close()
                return results

            report(f"Searching for '{search_term}'...")

            # --- Scroll through the feed to load results ---
            previously_seen_names = set()
            scroll_attempts = 0
            max_scroll_attempts = max(60, max_results // 3)  # Scale with target count
            stale_count = 0
            cooldown_interval = 25  # Pause every N results
            last_cooldown_at = 0

            while len(results) < max_results and scroll_attempts < max_scroll_attempts:
                scroll_attempts += 1

                # --- Cooldown pause every N results ---
                if len(results) >= last_cooldown_at + cooldown_interval and len(results) > 0:
                    last_cooldown_at = len(results)
                    pause_secs = random.uniform(15, 30)
                    report(f"Cooldown pause ({int(pause_secs)}s) to avoid detection... {len(results)} scraped so far.")
                    await asyncio.sleep(pause_secs)

                # Extract all visible listing items using JavaScript for reliability
                items = await page.evaluate("""() => {
                    const feed = document.querySelector('div[role="feed"]');
                    if (!feed) return [];
                    const links = feed.querySelectorAll('a[href*="/maps/place/"]');
                    return Array.from(links).map(a => ({
                        name: (a.getAttribute('aria-label') || '').trim(),
                        href: a.href
                    })).filter(item => item.name && item.href);
                }""")

                new_items_found = False

                for item in items:
                    if len(results) >= max_results:
                        break

                    name = item.get("name", "")
                    href = item.get("href", "")

                    if not name or name in previously_seen_names:
                        continue

                    previously_seen_names.add(name)
                    new_items_found = True

                    # Click into the listing to get details
                    try:
                        link = page.locator(f'a[aria-label="{name}"]').first
                        await link.click()
                        delay = _get_adaptive_delay(len(results))
                        await _random_delay(*delay)

                        detail = await _extract_business_detail(page, href)
                        if detail and detail.get("name"):
                            results.append(detail)
                            report(f"Scraped {len(results)}/{max_results}: {detail['name']}")

                    except Exception as e:
                        # If clicking fails, still record what we have from the listing
                        results.append({
                            "name": name,
                            "phone": "",
                            "website": "",
                            "facebook": "",
                            "instagram": "",
                            "whatsapp_direct": "",
                            "address": "",
                            "category": "",
                            "rating": "",
                            "reviews": "",
                            "email": "",
                            "maps_link": href,
                        })
                        report(f"Scraped {len(results)}/{max_results}: {name} (partial)")

                    # Navigate back to results list
                    try:
                        back_btn = page.locator('button[aria-label="Back"]')
                        if await back_btn.count() > 0:
                            await back_btn.first.click()
                            delay = _get_adaptive_delay(len(results))
                            await _random_delay(delay[0] * 0.6, delay[1] * 0.6)
                        else:
                            # Try pressing Escape or going back
                            await page.keyboard.press("Escape")
                            await _random_delay(1, 2)
                    except Exception:
                        try:
                            await page.goto(maps_url, wait_until="domcontentloaded", timeout=30000)
                            await _random_delay(3, 4)
                        except Exception:
                            pass

                if len(results) >= max_results:
                    break

                if not new_items_found:
                    stale_count += 1
                    if stale_count >= 3:
                        report("No more new results found.")
                        break
                else:
                    stale_count = 0

                # Scroll the feed panel down
                try:
                    scrolled = await page.evaluate("""() => {
                        const feed = document.querySelector('div[role="feed"]');
                        if (!feed) return false;
                        const before = feed.scrollTop;
                        feed.scrollTop += 800;
                        return feed.scrollTop !== before;
                    }""")
                    
                    if not scrolled:
                        report("Reached end of scrollable results.")
                        break
                    
                    delay = _get_adaptive_delay(len(results))
                    await _random_delay(*delay)

                    # Check for "end of list"
                    end_text = await page.evaluate("""() => {
                        const spans = document.querySelectorAll('span');
                        for (const s of spans) {
                            if (s.textContent.includes("end of list") || 
                                s.textContent.includes("You've reached the end")) {
                                return true;
                            }
                        }
                        return false;
                    }""")
                    if end_text:
                        report("Reached the end of the results list.")
                        break

                except Exception:
                    break

        except Exception as e:
            report(f"Error during scraping: {str(e)}")
        finally:
            await browser.close()

    report(f"Done! Scraped {len(results)} businesses.")
    return results


def _classify_website(url: str) -> dict:
    """
    Classify a URL as a real website or a social media link.
    Returns a dict with the appropriate field set.
    """
    if not url:
        return {"website": ""}

    url_lower = url.lower().strip()
    try:
        parsed = urlparse(url_lower if url_lower.startswith("http") else "https://" + url_lower)
        domain = parsed.netloc.replace("www.", "")
    except Exception:
        domain = url_lower

    # Facebook
    if any(fb in domain for fb in ["facebook.com", "fb.com", "fb.me", "m.facebook.com"]):
        return {"facebook": url, "website": ""}

    # Instagram
    if "instagram.com" in domain:
        return {"instagram": url, "website": ""}

    # WhatsApp
    if any(wa in domain for wa in ["wa.me", "whatsapp.com", "api.whatsapp.com"]):
        return {"whatsapp_direct": url, "website": ""}

    # TikTok (bonus — common in Malaysia/SEA)
    if "tiktok.com" in domain:
        return {"website": ""}  # skip tiktok, not useful for outreach

    # It's a real website
    return {"website": url}


async def _extract_business_detail(page, maps_link: str) -> dict:
    """Extract details from the currently-open business detail panel."""
    detail = {
        "name": "",
        "phone": "",
        "website": "",
        "facebook": "",
        "instagram": "",
        "whatsapp_direct": "",
        "address": "",
        "category": "",
        "rating": "",
        "reviews": "",
        "maps_link": maps_link,
    }

    await _random_delay(0.5, 1.5)

    # Use JavaScript to extract everything at once — more reliable than individual selectors
    info = await page.evaluate("""() => {
        const result = { name: '', category: '', rating: '', reviews: '', phone: '', website: '', address: '' };
        
        // Name
        const nameEl = document.querySelector('h1.DUwDvf') || document.querySelector('h1.fontHeadlineLarge') || document.querySelector('h1');
        if (nameEl) result.name = nameEl.textContent.trim();
        
        // Category
        const catEl = document.querySelector('button[jsaction*="category"]') || document.querySelector('.DkEaL');
        if (catEl) result.category = catEl.textContent.trim();
        
        // Rating
        const ratingEl = document.querySelector('div.F7nice span[aria-hidden="true"]') || document.querySelector('span.ceNzKf');
        if (ratingEl) result.rating = ratingEl.textContent.trim();
        
        // Reviews count
        const reviewsEl = document.querySelector('div.F7nice span span[aria-label]');
        if (reviewsEl) {
            const label = reviewsEl.getAttribute('aria-label') || '';
            const nums = label.match(/[\\d,]+/);
            if (nums) result.reviews = nums[0].replace(',', '');
        }
        
        // Info items (phone, website, address) — they use data-item-id attributes
        const buttons = document.querySelectorAll('button[data-item-id]');
        buttons.forEach(btn => {
            const dataId = btn.getAttribute('data-item-id') || '';
            const ariaLabel = btn.getAttribute('aria-label') || '';
            const text = btn.textContent.trim();
            
            if (dataId.startsWith('phone:') || dataId.includes('phone')) {
                result.phone = ariaLabel.replace('Phone:', '').trim() || text;
            }
            if (dataId.startsWith('authority') || dataId.startsWith('website')) {
                result.website = ariaLabel.replace('Website:', '').trim() || text;
            }
            if (dataId.startsWith('address') || dataId.startsWith('laddress')) {
                result.address = ariaLabel.replace('Address:', '').trim() || text;
            }
        });
        
        // Fallback: look for links
        if (!result.website) {
            const webLink = document.querySelector('a[data-item-id="authority"]') || document.querySelector('a[data-tooltip="Open website"]');
            if (webLink) result.website = webLink.href || webLink.textContent.trim();
        }
        
        if (!result.phone) {
            const phoneLink = document.querySelector('button[data-tooltip="Copy phone number"]');
            if (phoneLink) {
                const label = phoneLink.getAttribute('aria-label') || '';
                result.phone = label.replace('Phone:', '').trim();
            }
        }
        
        if (!result.address) {
            const addrEl = document.querySelector('button[data-item-id*="address"]');
            if (addrEl) result.address = (addrEl.getAttribute('aria-label') || addrEl.textContent).replace('Address:', '').trim();
        }
        
        return result;
    }""")

    if info:
        # Classify the website URL into the correct field
        raw_website = info.get("website", "")
        classified = _classify_website(raw_website)

        # Remove 'website' from info before merging (we'll use classified instead)
        info_clean = {k: v for k, v in info.items() if v and k != "website"}
        detail.update(info_clean)
        detail.update({k: v for k, v in classified.items() if v})

    return detail


async def _random_delay(min_sec: float = 1, max_sec: float = 3):
    """Sleep for a random duration to mimic human behavior."""
    await asyncio.sleep(random.uniform(min_sec, max_sec))
