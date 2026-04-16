from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
import sqlite3
import os
from datetime import datetime

# --- Database Setup ---
conn = sqlite3.connect('mamu_mobile.db')
cursor = conn.cursor()
cursor.execute('''CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, cnic TEXT, phone TEXT, 
    address TEXT, item TEXT, officer TEXT, total REAL, advance REAL, 
    monthly_inst REAL, remaining REAL, caf TEXT, delivery TEXT, g_name TEXT, g_phone TEXT)''')
conn.commit()

class MamuApp(App):
    def build(self):
        self.root = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        # Header
        self.root.add_widget(Label(text="INSTALLMENT SYSTEM", font_size='22sp', size_hint_y=None, height=60, color=(0.1, 0.6, 0.9, 1)))
        
        # Scrollable Area
        scroll = ScrollView()
        form = BoxLayout(orientation='vertical', size_hint_y=None, spacing=8, padding=10)
        form.bind(minimum_height=form.setter('height'))
        
        # Search Section (Name/ID/Phone/CAF)
        form.add_widget(Label(text="Search Record:", size_hint_y=None, height=30))
        self.search_input = TextInput(hint_text="Enter Name or CAF...", multiline=False, size_hint_y=None, height=45)
        form.add_widget(self.search_input)
        
        btn_search = Button(text="SEARCH", size_hint_y=None, height=50, background_color=(0.16, 0.5, 0.72, 1))
        btn_search.bind(on_press=self.search_data)
        form.add_widget(btn_search)

        # Input Fields Dictionary
        self.fields = {}
        labels = ["Name", "CNIC", "Phone", "Address", "Item", "Officer", "Total", "Advance", "Monthly Inst", "Remaining", "CAF", "G.Name", "G.Phone", "Date"]
        
        for l in labels:
            form.add_widget(Label(text=l + ":", size_hint_y=None, height=25, halign='left'))
            ti = TextInput(multiline=False, size_hint_y=None, height=40)
            form.add_widget(ti)
            self.fields[l] = ti
            
        # Action Buttons
        btn_save = Button(text="SAVE NEW CUSTOMER", size_hint_y=None, height=60, background_color=(0.15, 0.68, 0.37, 1))
        btn_save.bind(on_press=self.save_data)
        form.add_widget(btn_save)
        
        btn_receipt = Button(text="GENERATE RECEIPT (Text)", size_hint_y=None, height=50, background_color=(0.55, 0.27, 0.67, 1))
        btn_receipt.bind(on_press=self.make_receipt)
        form.add_widget(btn_receipt)
        
        # Payment Section
        form.add_widget(Label(text="--- INSTALLMENT COLLECTION ---", size_hint_y=None, height=50, color=(0.9, 0.5, 0.1, 1)))
        self.pay_input = TextInput(hint_text="Amount to Pay", multiline=False, size_hint_y=None, height=45)
        form.add_widget(self.pay_input)
        
        btn_pay = Button(text="CONFIRM PAYMENT", size_hint_y=None, height=50, background_color=(0.9, 0.5, 0.1, 1))
        btn_pay.bind(on_press=self.collect_cash)
        form.add_widget(btn_pay)

        # Reports
        btn_view_all = Button(text="VIEW ALL RECORDS", size_hint_y=None, height=50, background_color=(0.3, 0.3, 0.3, 1))
        btn_view_all.bind(on_press=lambda x: self.show_records("all"))
        form.add_widget(btn_view_all)

        # Exit
        btn_exit = Button(text="EXIT & BACKUP", size_hint_y=None, height=60, background_color=(0.75, 0.2, 0.2, 1))
        btn_exit.bind(on_press=self.exit_app)
        form.add_widget(btn_exit)

        scroll.add_widget(form)
        self.root.add_widget(scroll)
        return self.root

    def save_data(self, instance):
        try:
            data = [self.fields[l].text for l in self.fields]
            cursor.execute("INSERT INTO customers (name,cnic,phone,address,item,officer,total,advance,monthly_inst,remaining,caf,g_name,g_phone,delivery) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", tuple(data))
            conn.commit()
            self.clear_all()
        except: pass

    def search_data(self, instance):
        q = self.search_input.text
        cursor.execute("SELECT * FROM customers WHERE name LIKE ? OR phone=? OR caf=?", (f'%{q}%', q, q))
        row = cursor.fetchone()
        if row:
            # Database order: id, name, cnic, phone, address, item, officer, total, advance, monthly_inst, remaining, caf, delivery, g_name, g_phone
            # Field keys: Name, CNIC, Phone, Address, Item, Officer, Total, Advance, Monthly Inst, Remaining, CAF, G.Name, G.Phone, Date
            data_map = [row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10], row[11], row[13], row[14], row[12]]
            keys = ["Name", "CNIC", "Phone", "Address", "Item", "Officer", "Total", "Advance", "Monthly Inst", "Remaining", "CAF", "G.Name", "G.Phone", "Date"]
            for i, key in enumerate(keys):
                self.fields[key].text = str(data_map[i])

    def collect_cash(self, instance):
        caf, amt = self.fields["CAF"].text, self.pay_input.text
        if caf and amt:
            cursor.execute("SELECT remaining FROM customers WHERE caf=?", (caf,))
            rem = cursor.fetchone()
            if rem:
                new_val = rem[0] - float(amt)
                cursor.execute("UPDATE customers SET remaining=? WHERE caf=?", (new_val, caf))
                conn.commit()
                self.fields["Remaining"].text = str(new_val)
                self.pay_input.text = ""

    def make_receipt(self, instance):
        name = self.fields["Name"].text
        if name:
            filename = f"Receipt_{name}.txt"
            with open(filename, "w") as f:
                f.write(f"MAMU BUSINESS\nCust: {name}\nItem: {self.fields['Item'].text}\nRemaining: {self.fields['Remaining'].text}\nDate: {datetime.now()}")

    def clear_all(self):
        for key in self.fields: self.fields[key].text = ""

    def exit_app(self, instance):
        if not os.path.exists('Backups'): os.makedirs('Backups')
        import shutil
        shutil.copy2('mamu_mobile.db', f"Backups/bk_{datetime.now().strftime('%d%m')}.db")
        App.get_running_app().stop()

if __name__ == '__main__':
    MamuApp().run()
