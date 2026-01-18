import unittest
import logging
import random
import time
import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException, NoSuchElementException

# --- GELİŞMİŞ LOGLAMA AYARLARI ---
# Logları hem konsola hem de bir dosyaya yazacak yapı
log_filename = f"test_execution_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(message)s',
    handlers=[
        logging.FileHandler("test_execution.log", encoding='utf-8'), # Tüm logları dosyaya yazar
        logging.StreamHandler() # Logları konsola (terminale) basar
    ]
)
logger = logging.getLogger()

# --- YAPILANDIRMA VE ELEMENTLER ---
class Config:
    URL = "https://qatestcase.myideasoft.com/"
    SEARCH_KEY = "ürün"
    TARGET_QTY = "5"
    TIMEOUT = 20 # Bekleme süresini geniş tuttuk

class Locators:
    SEARCH_INPUT = (By.NAME, "q")
    PRODUCT_LINK = (By.CSS_SELECTOR, ".showcase-content a, .product-link a, .product-item a") 
    QTY_INPUT = (By.ID, "qty-input")
    ADD_TO_CART_BTN = (By.XPATH, "//a[contains(@class, 'add-to-cart-button') or contains(@id, 'add-to-cart-button')]")
    ADD_TO_CART_BTN_ALT = (By.XPATH, "//*[contains(text(), 'SEPETE EKLE')]")
    SUCCESS_MSG = (By.XPATH, "//*[contains(text(), 'SEPETİNİZE EKLENMİŞTİR') or contains(text(), 'Sepetinize Eklendi')]")
    CART_QTY_INPUT = (By.XPATH, f"//input[@value='{Config.TARGET_QTY}']")

# --- TEMEL TEST SINIFI ---
class BaseTest(unittest.TestCase):
    
    def setUp(self):
        logger.info("-" * 50)
        logger.info("TEST BAŞLATILIYOR: Tarayıcı hazırlanıyor...")
        options = webdriver.ChromeOptions()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-notifications")
        
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, Config.TIMEOUT)
        logger.info("Tarayıcı açıldı ve ayarlar yüklendi.")

    def tearDown(self):
        if self.driver:
            self.driver.quit()
            logger.info("Tarayıcı kapatıldı.")
            logger.info("TEST SONLANDI.")
            logger.info("-" * 50)

    def take_screenshot(self, name):
        """Hata anında ekran görüntüsü alır"""
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"ERROR_{name}_{timestamp}.png"
        self.driver.save_screenshot(filename)
        logger.info(f"EKRAN GÖRÜNTÜSÜ KAYDEDİLDİ: {filename}")

    def wait_and_click(self, locator, description="Element"):
        """Detaylı loglama ile tıklama işlemi"""
        logger.info(f"[{description}] Tıklama işlemi deneniyor... Locator: {locator}")
        try:
            element = self.wait.until(EC.element_to_be_clickable(locator))
            element.click()
            logger.info(f"[{description}] Standart tıklama BAŞARILI.")
        except (TimeoutException, ElementClickInterceptedException) as e:
            logger.warning(f"[{description}] Standart tıklama yapılamadı. Sebebi: {str(e).splitlines()[0]}")
            logger.info(f"[{description}] JavaScript ile tıklama deneniyor...")
            try:
                element = self.driver.find_element(*locator)
                self.driver.execute_script("arguments[0].click();", element)
                logger.info(f"[{description}] JS Tıklama BAŞARILI.")
            except Exception as js_err:
                logger.error(f"[{description}] JS Tıklama da BAŞARISIZ oldu!")
                raise js_err # Hatayı yukarı fırlat ki test dursun

    def click_random_element(self, locator, description="Rastgele Ürün"):
        """Rastgele seçim yapar ve seçilenin ismini loglar"""
        logger.info(f"[{description}] Listeleme ve seçim işlemi başlıyor... Locator: {locator}")
        
        try:
            self.wait.until(EC.presence_of_all_elements_located(locator))
            elements = self.driver.find_elements(*locator)
            count = len(elements)
            logger.info(f"[{description}] Sayfada toplam {count} adet öğe bulundu.")
            
            if count == 0:
                raise NoSuchElementException("Listede seçilecek öğe bulunamadı.")

            # Rastgele seçim
            random_element = random.choice(elements)
            
            # Hata ayıklama için ürün ismini almaya çalış
            try:
                element_text = random_element.text
                if not element_text: # Text boşsa attribute dene
                    element_text = random_element.get_attribute("title")
            except:
                element_text = "İsimsiz Ürün"

            logger.info(f"[{description}] Seçilen Ürün: '{element_text}' (Index: {elements.index(random_element)})")

            # Scroll
            logger.info(f"[{description}] Seçilen ürüne scroll yapılıyor.")
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", random_element)
            time.sleep(1)

            # Tıkla
            try:
                random_element.click()
                logger.info(f"[{description}] Seçilen ürüne tıklandı.")
            except:
                logger.warning(f"[{description}] Tıklama engellendi, JS kullanılıyor.")
                self.driver.execute_script("arguments[0].click();", random_element)
                logger.info(f"[{description}] JS ile tıklandı.")

        except Exception as e:
            logger.error(f"[{description}] Seçim sırasında kritik hata!")
            raise e

    def wait_and_send_keys(self, locator, text, press_enter=False, description="Input"):
        logger.info(f"[{description}] Veri girişi yapılıyor: '{text}' -> Locator: {locator}")
        try:
            element = self.wait.until(EC.visibility_of_element_located(locator))
            element.clear()
            element.send_keys(text)
            if press_enter:
                element.send_keys(Keys.ENTER)
                logger.info(f"[{description}] Veri girildi ve ENTER'a basıldı.")
            else:
                logger.info(f"[{description}] Veri başarıyla girildi.")
        except Exception as e:
            logger.error(f"[{description}] Veri girişi BAŞARISIZ! Hata detayı aşağıdadır.")
            raise e

    def check_element(self, locator, error_message):
        """Assertion için kontrol yapar ve detaylı log basar"""
        logger.info(f"[Kontrol] Element aranıyor: {locator}")
        try:
            self.wait.until(EC.presence_of_element_located(locator))
            logger.info(f"[Kontrol] BAŞARILI: Element bulundu.")
            return True
        except TimeoutException:
            logger.error(f"[Kontrol] BAŞARISIZ: {error_message}")
            return False

# --- TEST SENARYOSU ---
class TestIdeaSoftCart(BaseTest):

    def test_add_random_product_to_cart(self):
        try:
            # 1. Siteye Git
            logger.info("ADIM 1: Site ziyareti")
            self.driver.get(Config.URL)
            logger.info(f"URL açıldı: {Config.URL}")

            # 2. Arama Yap
            logger.info("ADIM 2: Ürün arama")
            self.wait_and_send_keys(Locators.SEARCH_INPUT, Config.SEARCH_KEY, press_enter=True, description="Arama Kutusu")
            
            # 3. Rastgele Ürün Seç
            logger.info("ADIM 3: Rastgele ürün seçimi")
            self.click_random_element(Locators.PRODUCT_LINK, description="Ürün Listesi")
            
            # 4. Adet Gir
            logger.info("ADIM 4: Adet bilgisi girişi")
            self.wait_and_send_keys(Locators.QTY_INPUT, Config.TARGET_QTY, description="Adet Alanı")
            
            # 5. Sepete Ekle
            logger.info("ADIM 5: Sepete ekleme")
            try:
                self.wait_and_click(Locators.ADD_TO_CART_BTN, description="Sepete Ekle Butonu")
            except:
                logger.warning("Ana buton bulunamadı, alternatif deneniyor...")
                self.wait_and_click(Locators.ADD_TO_CART_BTN_ALT, description="Alternatif Sepet Butonu")

            # 6. Mesaj Kontrolü
            logger.info("ADIM 6: Başarı mesajı kontrolü")
            is_msg_seen = self.check_element(Locators.SUCCESS_MSG, "Sepete eklendi mesajı çıkmadı!")
            if not is_msg_seen:
                raise Exception("Assertion Hatası: Başarı mesajı görüntülenmedi.")
            
            # 7. Sepete Git
            logger.info("ADIM 7: Sepet sayfasına gidiliyor")
            self.driver.get(f"{Config.URL}sepet")

            # 8. Kontrol
            logger.info("ADIM 8: Sepet içeriği kontrolü")
            is_qty_correct = self.check_element(Locators.CART_QTY_INPUT, f"Sepette {Config.TARGET_QTY} adet ürün yok!")
            
            if is_qty_correct:
                logger.info(">>> TEST SONUCU: BAŞARILI <<<")
            else:
                raise Exception("Assertion Hatası: Sepet adedi uyuşmuyor.")

        except Exception as e:
            # BURASI KRİTİK: Hata olduğunda tam olarak ne olduğunu logla
            logger.error("!!! TEST SIRASINDA KRİTİK BİR HATA OLUŞTU !!!")
            logger.exception(e) # Bu komut Python'un tam hata izini (Traceback) loga basar
            self.take_screenshot("Test_Failure")
            self.fail(f"Test başarısız oldu. Hata: {str(e)}")

if __name__ == "__main__":
    unittest.main()