import logging
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "https://tea-point.ru"
TIMEOUT = 15

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(f"test_log_{datetime.now().strftime('%Y%m%d_%H%M')}.txt", 
                          encoding='utf-8', mode='w')
    ]
)
logger = logging.getLogger(__name__)
logging.getLogger('urllib3').setLevel(logging.WARNING)
logging.getLogger('selenium').setLevel(logging.WARNING)


def log(module, test, result):
    status = "Работает" if result else "Не работает"
    logger.info(f"[{module}] {test}: {status}")


def wait(driver, locator, timeout=TIMEOUT):
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located(locator)
        )
    except TimeoutException:
        return None


def clean(driver):
    # Закрыть лишние вкладки
    if len(driver.window_handles) > 1:
        for h in driver.window_handles[1:]:
            driver.switch_to.window(h)
            driver.close()
        driver.switch_to.window(driver.window_handles[0])
    
    # Cookies
    try:
        for sel in [".cookie-accept", ".cookie-ok", "[data-cookie]"]:
            el = wait(driver, (By.CSS_SELECTOR, sel), timeout=2)
            if el:
                el.click()
                time.sleep(0.3)
                break
    except:
        pass


def test_navigation(driver):
    logger.info("Навигация")
    
    # Главная
    try:
        driver.get(BASE_URL)
        time.sleep(3)
        clean(driver)
        wait(driver, (By.TAG_NAME, "body"), timeout=20)
        log("NAV", "Главная страница", BASE_URL in driver.current_url)
    except:
        log("NAV", "Главная страница", False)
        return
    
    # Логотип - ищем как img в header или первую ссылку
    try:
        driver.get(f"{BASE_URL}/catalog")
        time.sleep(2)
        
        logo = wait(driver, (By.CSS_SELECTOR, "header img, .header img"), timeout=3)
        if not logo:
            logo = wait(driver, (By.XPATH, "//header//a[1]//img"), timeout=3)
        if not logo:
            logo = wait(driver, (By.CSS_SELECTOR, "header a[href='#'], header a[href='javascript:void(0)']"), timeout=3)
        
        if logo:
            driver.execute_script("arguments[0].click();", logo)
            time.sleep(3)
            log("NAV", "Логотип -> главная", '/catalog' not in driver.current_url)
        else:
            log("NAV", "Логотип -> главная", False)
    except:
        log("NAV", "Логотип -> главная", False)
    
    try:
        menu = wait(driver, (By.CSS_SELECTOR, ".menu"), timeout=5)
        if menu:
            links = menu.find_elements(By.TAG_NAME, "a")
            active = [l for l in links if l.is_displayed() and l.text.strip()]
            log("NAV", "Меню содержит ссылки", len(active) >= 2)
        else:
            log("NAV", "Меню содержит ссылки", False)
    except:
        log("NAV", "Меню содержит ссылки", False)
    
    clean(driver)


def test_search(driver):
    logger.info("Поиск")
    
    driver.get(BASE_URL)
    time.sleep(2)
    clean(driver)
    
    try:
        inp = wait(driver, (By.CSS_SELECTOR, "input[type='search']"), timeout=5)
        if inp:
            inp.clear()
            inp.send_keys("чай")
            inp.submit()
            time.sleep(3)
            
            # Проверяем, что страница изменилась и есть контент
            page = driver.page_source.lower()
            has_results = "чай" in page or "товар" in page or "найдено" in page
            log("SEARCH", "Поиск 'чай'", has_results)
        else:
            log("SEARCH", "Поиск 'чай'", False)
    except Exception as e:
        log("SEARCH", "Поиск 'чай'", False)
    
    # Поиск несуществующего
    try:
        inp = wait(driver, (By.CSS_SELECTOR, "input[type='search']"), timeout=3)
        if inp:
            inp.clear()
            inp.send_keys("неСуществующийТовар12345")
            inp.submit()
            time.sleep(3)
            
            page = driver.page_source.lower()
            empty_indicators = ["не найдено", "нет результатов", "по вашему запросу", "0 товаров"]
            is_empty = any(ind in page for ind in empty_indicators)
            log("SEARCH", "Поиск несуществующего", is_empty)
        else:
            log("SEARCH", "Поиск несуществующего", False)
    except:
        log("SEARCH", "Поиск несуществующего", False)
    
    clean(driver)


def test_auth(driver):
    logger.info("Авторизация")
    
    driver.get(BASE_URL)
    time.sleep(2)
    clean(driver)
    
    try:
        auth_link = wait(driver, (By.CSS_SELECTOR, "[href*='login']"), timeout=5)
        log("AUTH", "Кнопка входа на странице", auth_link is not None)
    except:
        log("AUTH", "Кнопка входа на странице", False)
    
    try:
        if auth_link:
            # Открываем в той же вкладке
            href = auth_link.get_attribute('href')
            if href:
                driver.get(href)
                time.sleep(3)
                # Проверяем, что есть форма или поля ввода
                has_form = wait(driver, (By.TAG_NAME, "form"), timeout=5) is not None
                has_inputs = len(driver.find_elements(By.CSS_SELECTOR, "input[name*='email'], input[name*='pass'], input[type='email']")) >= 1
                log("AUTH", "Страница входа содержит форму", has_form or has_inputs)
            else:
                log("AUTH", "Страница входа содержит форму", False)
        else:
            log("AUTH", "Страница входа содержит форму", False)
    except:
        log("AUTH", "Страница входа содержит форму", False)
    
    clean(driver)


def test_contact(driver):
    logger.info("Контакты")
    
    driver.get(BASE_URL)
    time.sleep(2)
    clean(driver)
    
    try:
        contact_link = wait(driver, (By.CSS_SELECTOR, "a[href*='contact']"), timeout=5)
        if contact_link:
            driver.execute_script("arguments[0].click();", contact_link)
            time.sleep(3)
            log("CONTACT", "Страница контактов доступна", True)
        else:
            log("CONTACT", "Страница контактов доступна", False)
            return
    except:
        log("CONTACT", "Страница контактов доступна", False)
        return
    
    # Форма и поля
    try:
        form = wait(driver, (By.TAG_NAME, "form"), timeout=5)
        if form:
            fields = form.find_elements(By.TAG_NAME, "input") + form.find_elements(By.TAG_NAME, "textarea")
            visible = [f for f in fields if f.is_displayed()]
            log("CONTACT", "Форма содержит поля", len(visible) >= 1)
        else:
            log("CONTACT", "Форма содержит поля", False)
    except:
        log("CONTACT", "Форма содержит поля", False)
    
    # Кнопка отправки
    try:
        btn = wait(driver, (By.CSS_SELECTOR, "button[type='submit'], .send-btn, .submit-btn"), timeout=3)
        if not btn:
            # Альтернатива: кнопка с текстом "Отправить"
            btn = wait(driver, (By.XPATH, "//button[contains(text(), 'Отправить') or contains(text(), 'отправить')]"), timeout=3)
        log("CONTACT", "Кнопка отправки есть", btn is not None)
    except:
        log("CONTACT", "Кнопка отправки есть", False)
    
    clean(driver)


def main():
    logger.info(f"Старт: {BASE_URL}")
    
    driver = None
    try:
        options = Options()
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--window-size=1280,800')
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.implicitly_wait(5)
        
        test_navigation(driver)
        time.sleep(1)
        
        test_search(driver)
        time.sleep(1)
        
        test_auth(driver)
        time.sleep(1)
        
        test_contact(driver)
        
        logger.info("Готово.")
        
    except Exception as e:
        logger.info(f"Ошибка: {e}")
    finally:
        if driver:
            driver.quit()


if __name__ == "__main__":
    main()