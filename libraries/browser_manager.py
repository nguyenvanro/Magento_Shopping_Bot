from robocorp import browser

class BrowserManager:
    """Handles browser initialization and basic navigation"""
    def __init__(self):
        self.page = None
    
    def initialize_browser(self, base_url: str):
        """Initialize and configure the browser"""
        browser.configure()
        self.page = browser.goto(base_url)
        self.page.wait_for_selector("div.page-wrapper")
        return self.page
    
    def close_ad_overlay(self):
        """Close any ad overlays that might interfere"""
        try:
            ad_iframes = self.page.query_selector_all("iframe[id^='aswift']")
            for iframe in ad_iframes:
                self.page.evaluate("el => el.style.display = 'none'", iframe)
            print(f"✅ Đã ẩn {len(ad_iframes)} iframe quảng cáo.")
        except Exception as e:
            print(f"⚠️ Lỗi khi xử lý overlay quảng cáo: {e}")