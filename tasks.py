import os
import sys
import pandas as pd
from robocorp import browser
from datetime import datetime
from robocorp.tasks import task
from typing import List, Dict, Optional, Tuple

class MagentoConfig:
    """Configuration class for Magento store"""
    BASE_URL = "https://magento.softwaretestingboard.com"
    

class ProductOrder:
    """Class representing a product order with color, size and quantity"""
    def __init__(self, color: str, size: str, quantity: int):
        self.color = color
        self.size = size
        self.quantity = quantity

    @classmethod
    def from_dict(cls, data: Dict) -> 'ProductOrder':
        return cls(
            color=data["color"],
            size=data["size"],
            quantity=data["quatity"]
        )

class BrowserManager:
    """Handles browser initialization and basic navigation"""
    def __init__(self):
        self.page = None
    
    def initialize_browser(self):
        """Initialize and configure the browser"""
        browser.configure()
        self.page = browser.goto(MagentoConfig.BASE_URL)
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

class LoginHandler:
    """Handles login functionality"""
    def __init__(self, page):
        self.page = page
    
    def perform_login(self):
        """Perform login with configured credentials"""
        self.page.click("a[href*='login']")
        self.page.fill("#email", MagentoConfig.LOGIN_CREDENTIALS["email"])
        self.page.fill("#pass", MagentoConfig.LOGIN_CREDENTIALS["pass"])
        self.page.click("#send2")
        self._verify_login_success()
    
    def _verify_login_success(self):
        """Verify login was successful"""
        self.page.wait_for_selector(".greet.welcome .logged-in", timeout=20000)
        welcome_element = self.page.query_selector(".greet.welcome .logged-in")

        if not welcome_element:
            raise Exception("❌ Login failed: element not found.")

        welcome_text = welcome_element.inner_text().strip()
        if not welcome_text.startswith("Welcome"):
            raise Exception(f"❌ Login failed: unexpected welcome text: '{welcome_text}'")

        print(f"✅ Logged in successfully as: {welcome_text}")

class NavigationHandler:
    """Handles site navigation"""
    def __init__(self, page):
        self.page = page
    
    def navigate_to_tops(self) -> Tuple[bool, object]:
        """Navigate to Men > Tops section"""
        men_selector = f"a[href='{MagentoConfig.BASE_URL}/men.html']"
        tops_selector = f"a[href='{MagentoConfig.BASE_URL}/men/tops-men.html']"
        
        for attempt in range(3):
            if attempt > 0:
                self.page.goto(f"{MagentoConfig.BASE_URL}/men.html", wait_until="load")
                print("🔄 Reloaded men.html")

            self.page.wait_for_selector(men_selector)
            self.page.hover(men_selector)
            print("✅ Hover Men.")

            self.page.wait_for_selector(tops_selector)
            self.page.click(tops_selector)
            print("✅ Clicked on 'Tops' under 'Men'.")

            try:
                self.page.wait_for_url("**/men/tops-men.html")
                print("✅ Navigated to 'Tops' page.")
                return True, self.page
            except Exception as e:
                print(f"⚠️ Lỗi trong lần thử #{attempt + 1}: {e}")
                BrowserManager().close_ad_overlay()

        print("❌ Không thể truy cập trang 'Tops' sau 3 lần thử.")
        return False, self.page
    
    def go_to_next_page(self) -> bool:
        """Navigate to next page if available"""
        try:
            next_button = self.page.query_selector("li.pages-item-next a.next")
            if next_button:
                next_button.click()
                self.page.wait_for_load_state("networkidle")
                print("✅ Đã chuyển sang trang kế tiếp.")
                return True
            print("ℹ️ Không còn trang kế tiếp.")
            return False
        except Exception as e:
            print(f"⚠️ Lỗi khi click nút Next: {e}")
            return False

class ProductHandler:
    """Handles product selection and options"""
    def __init__(self, page):
        self.page = page
    
    def extract_available_options(self, option_type: str) -> List[str]:
        """Extract available options for a given type (color/size)"""
        option_selector = f"div.swatch-attribute.{option_type} div.swatch-option"
        options = self.page.query_selector_all(option_selector)
        return [opt.inner_text().strip() for opt in options]
    
    def open_product_detail(self, href: str):
        """Open product detail in new tab"""
        new_tab = self.page.context.new_page()
        new_tab.goto(href)
        new_tab.wait_for_selector("#product-addtocart-button")
        return new_tab
    
    def select_product_option(self, detail_tab, option_type: str, value: str) -> bool:
        """Select a specific product option (color/size)"""
        option_selector = f"div.swatch-attribute.{option_type} div.swatch-option"
        options = detail_tab.query_selector_all(option_selector)
        
        for opt in options:
            if opt.get_attribute("aria-label").strip().lower() == value.lower():
                opt.click()
                print(f"✔ Chọn {option_type}: {value}")
                return True
        print(f"✘ Không tìm thấy {option_type}: {value}")
        return False
    
    def set_product_quantity(self, detail_tab, quantity: int):
        """Set product quantity"""
        try:
            qty_input = detail_tab.query_selector("input[name='qty']")
            if qty_input:
                qty_input.fill(str(quantity))
                print(f"📝 Nhập số lượng: {quantity}")
        except Exception as e:
            print(f"⚠️ Không thể nhập số lượng: {e}")

class CartHandler:
    """Handles cart operations"""
    @staticmethod
    def add_product_to_cart(page, product_name: str):
        """Add product to cart"""
        page.click("#product-addtocart-button")
        try:
            page.wait_for_selector(".message-success", timeout=5000)
            print(f"✅ Đã thêm vào giỏ: {product_name}")
            return True
        except Exception:
            print(f"❌ Thêm vào giỏ thất bại: {product_name}")
            return False
    
    @staticmethod
    def check_add_to_cart_success(detail_tab, timeout=15000) -> bool:
        """Check if product was successfully added to cart"""
        try:
            detail_tab.wait_for_selector("div.message-success", timeout=timeout)
            message = detail_tab.inner_text("div.message-success")
            print(f"✅ Thêm sản phẩm thành công: {message.strip()}")
            return True
        except Exception as e:
            print(f"Lỗi: {e}")
            print("❌ Không thấy thông báo thêm vào giỏ hàng.")
            return False

class DataRecorder:
    """Handles data recording to Excel"""
    @staticmethod
    def write_purchase_to_excel(
        product_name: str,
        color: str,
        size: str,
        quantity: int,
        price: str,
        file_path: str = "purchase_results.xlsx"
    ):
        """Record purchase details to Excel file"""
        item_description = f"{product_name} - {color} - Size {size}"
        purchase_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        new_row = {
            "Item": item_description,
            "Quantity": quantity,
            "Price": price,
            "Time": purchase_time
        }

        if not os.path.exists(file_path):
            df = pd.DataFrame([new_row])
        else:
            df = pd.read_excel(file_path)
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

        df.to_excel(file_path, index=False)
        print(f"✅ Đã ghi kết quả vào file: {file_path}")

class MagentoAutomation:
    """Main class orchestrating the Magento automation"""
    def __init__(self):
        self.browser_manager = BrowserManager()
        self.page = None
        self.orders = [
            ProductOrder.from_dict(item) for item in [
                {"color": "Blue", "size": "XS", "quatity": 1},
                {"color": "Yellow", "size": "XL", "quatity": 2},
                {"color": "Purple", "size": "M", "quatity": 4}
            ]
        ]
    
    def run(self):
        """Run the complete automation workflow"""
        print("🚀 Starting Magento purchase process...")
        
        self._initialize_session()
        self._process_orders()
        
        print("✅ Purchase process completed.")
    
    def _initialize_session(self):
        """Initialize browser session and login"""
        self.page = self.browser_manager.initialize_browser()
        LoginHandler(self.page).perform_login()
        
        is_success, self.page = NavigationHandler(self.page).navigate_to_tops()
        if not is_success:
            sys.exit()
    
    def _process_orders(self):
        """Process all product orders"""
        for order in self.orders:
            self._process_single_order(order)
    
    def _process_single_order(self, order: ProductOrder):
        """Process a single product order"""
        print(f"\nProcessing order: {order.color}, Size {order.size}, Qty {order.quantity}")
        
        product_handler = ProductHandler(self.page)
        navigation_handler = NavigationHandler(self.page)
        
        page_num = 1
        while True:
            url = f'{MagentoConfig.BASE_URL}/men/tops-men.html?p={page_num}&product_list_order=price'
            self.page.goto(url)
            
            if self._try_add_product_to_cart(order, product_handler):
                break
            
            if not navigation_handler.go_to_next_page():
                print("ℹ️ Reached last page without finding matching product.")
                break
            page_num += 1
    
    def _try_add_product_to_cart(self, order: ProductOrder, product_handler: ProductHandler) -> bool:
        """Try to add a matching product to cart, return True if successful"""
        product_links = self.page.query_selector_all("a.product-item-link")
        product_prices = self.page.query_selector_all("span.price")
        print(f"🔍 Products found: {len(product_links)}, Prices found: {len(product_prices)}")
        
        for idx, link in enumerate(product_links, start=1):
            href = link.get_attribute("href")
            product_name = link.inner_text().strip()
            
            if not href:
                print(f"❌ Missing product link [{idx}]")
                continue
            
            product_item = link.evaluate_handle("el => el.closest('li.product-item')")
            price_el = product_item.query_selector(".price")
            price = price_el.inner_text().strip() if price_el else "N/A"
            
            print(f"\n▶️ [{idx}] Opening: {product_name}")
            detail_tab = product_handler.open_product_detail(href)
            
            try:
                if not (product_handler.select_product_option(detail_tab, "color", order.color) and
                        product_handler.select_product_option(detail_tab, "size", order.size)):
                    print("❌ Product doesn't match required options. Skipping.")
                    detail_tab.close()
                    continue
                
                product_handler.set_product_quantity(detail_tab, order.quantity)
                
                if CartHandler.add_product_to_cart(detail_tab, product_name):
                    if CartHandler.check_add_to_cart_success(detail_tab):
                        DataRecorder.write_purchase_to_excel(
                            product_name=product_name,
                            color=order.color,
                            size=order.size,
                            quantity=order.quantity,
                            price=price
                        )
                        detail_tab.close()
                        return True
                
                print("⚠️ Possible issue adding product to cart.")
            finally:
                detail_tab.close()
        
        return False

@task
def magento_buy():
    """Task entry point for Robocorp"""
    automation = MagentoAutomation()
    automation.run()