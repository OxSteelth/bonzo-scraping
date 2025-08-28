from pathlib import Path
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions
from PyQt5.QtCore import *
from datetime import datetime, date
from time import sleep
import time
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive
from oauth2client.service_account import ServiceAccountCredentials
import pkg_resources
import platform


start_time = time.time()


class Bot:
    running = False
    log_signal = None

    def __init__(self, login_url, email, password, outlet, target_url, date_from, date_to, folder_id):
        # Login
        self.login_url = login_url
        self.email = email
        self.password = password
        self.outlet = outlet

        # Url and date range of the website you want to automatically access
        self.target_url = target_url
        self.date_from = date_from
        self.date_to = date_to

        # other
        self.folder_id = folder_id

    def is_settings_valid(self):
        if not self.target_url:
            return False
        return True

    def log(self, msg):
        now_time = time.time()
        elapsed_min = int((now_time - start_time) / 60)
        dt_str = datetime.now().strftime("%Y/%m/%d %H:%M:%S")
        output = "{}: [{} min(s)]  {}".format(dt_str, elapsed_min, msg)

        print(output)
        # write to file
        log_file = open("log.txt", "a", encoding='utf-8')
        log_file.write("{}\n".format(output))
        log_file.close()
        # generate signal
        self.log_signal.emit(output)

    def save_accounts(self, accounts):
        f = open("accounts.txt", "a", encoding='utf-8')
        f.write(",".join(accounts) + ",")
        f.close()

    def select_collection(self):
        """Select collection to extract data"""
        while True:
            try:
                self.driver.get(self.target_url)
                sleep(3)
                break
            except:
                continue

    def upload_file_to_gdrive(self, folder_id, path, file_name):
        gauth = GoogleAuth()
        # NOTE: if you are getting storage quota exceeded error, create a new service account, and give that service account permission to access the folder and replace the google_credentials.
        gauth.credentials = ServiceAccountCredentials.from_json_keyfile_name(pkg_resources.resource_filename(__name__, "credentials.json"), scopes=['https://www.googleapis.com/auth/drive'])

        drive = GoogleDrive(gauth)

        file = drive.CreateFile({'parents': [{"id": folder_id}], 'title': file_name})

        file.SetContentFile(path + '/' + file_name)
        file.Upload()

    def extract(self):
        """Extract data one by one"""
        base_dir = Path(__file__).resolve().parent
        # Driver of the browser you use
        try:
            os_type = platform.system()
            if os_type == 'Windows':
                self.driver = webdriver.Chrome("chromedriver.exe")
            elif os_type == 'Linux':
                self.driver = webdriver.Chrome("{0}/chromedriver".format(base_dir))
            elif os_type == 'Darwin':
                chrome_options = webdriver.ChromeOptions()
                chrome_options.add_argument("--remote-debugging-port=9222")
                self.driver = webdriver.Chrome("{0}/chromedriver".format(base_dir), chrome_options=chrome_options)
            else:
                self.log("Not recognized OS type.")
                return
        except Exception as e:
            self.log(str(e))
            return

        # start log
        self.log("Bot started ...")

        # Select collection
        self.select_collection()

        while (True):
            # wait until tables are loaded
            WebDriverWait(self.driver, 60).until(expected_conditions.presence_of_element_located((By.XPATH, '//*[@id="serverList"]/div/div/div[3]/table')))
            sleep(1)

            self.log("Retrieving data ...")

            # find target table body
            body = self.driver.find_elements('xpath', '//*[@id="serverList"]/div/div/div[3]/table/tbody')

            accounts = []
            # retrieve the accounts
            records = body[0].find_elements('xpath', './/tr')
            for record in records:
                try:
                    account = record.find_element('xpath', './/td[1]/div[2]').text.strip()
                    balance = record.find_element('xpath', './/td[2]/div[2]').text.strip()
                    if balance != '0':
                        accounts.append(account)
                except:
                    pass

            self.log("Saving extracts ...")

            if len(accounts) > 0:
                self.save_accounts(accounts)

            element = self.driver.find_element(By.XPATH, '//*[@id="pagination-next"]')
            self.driver.execute_script("arguments[0].click();", element)

        # close driver
        self.driver.close()

        self.log("Finished.")
