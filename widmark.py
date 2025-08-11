# alcohol_calc_full_app.py
from kivy.app import App
from kivy.uix.tabbedpanel import TabbedPanel
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp

# ===== 공통 상수 =====
ETHANOL_DENSITY = 0.789  # g/ml
DRINKS = {
    "소주": (360, 16.5),
    "맥주": (500, 4.5),
    "막걸리": (750, 6.0),
    "양주": (500, 40.0),
    "와인": (750, 12.0),
    "직접입력": (0, 0)
}

# ===== 계산 함수 =====
def grams_of_ethanol(volume_ml, abv):
    return volume_ml * (abv / 100.0) * ETHANOL_DENSITY

def widmark_bac(weight, volume_ml, abv, hours, vd=0.71, beta=0.15):
    A = grams_of_ethanol(volume_ml, abv)
    Vd = weight * vd
    ebac = (A / Vd) - (beta * hours)
    if ebac < 0:
        ebac = 0
    bac_percent = ebac / 10
    return ebac, bac_percent

def hofmann_calc(speed_kmh, reaction_time, friction_coeff):
    # 단순 제동거리 공식: 제동거리 = 반응거리 + 제동거리
    speed_ms = speed_kmh / 3.6
    reaction_distance = speed_ms * reaction_time
    braking_distance = (speed_ms ** 2) / (2 * 9.81 * friction_coeff)
    return reaction_distance + braking_distance

def leibniz_calc(force, distance):
    # 일(E) = 힘(F) × 거리(d)
    return force * distance

# ===== 팝업 =====
def show_help(text):
    popup = Popup(title="도움말", content=Label(text=text), size_hint=(0.8, 0.4))
    popup.open()

# ===== 메인 탭 패널 =====
class MainTabs(TabbedPanel):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.do_default_tab = False
        self.tab_width = dp(110)

        # 탭 생성
        self.add_widget(self.make_widmark_tab())
        self.add_widget(self.make_hofmann_tab())
        self.add_widget(self.make_leibniz_tab())

    # ===== Widmark 탭 =====
    def make_widmark_tab(self):
        layout = ScrollView()
        box = BoxLayout(orientation='vertical', padding=10, spacing=10, size_hint_y=None)
        box.bind(minimum_height=box.setter('height'))

        # 체중
        w_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.weight_input = TextInput(hint_text='체중(kg)', multiline=False)
        w_help = Button(text='?', size_hint_x=None, width=dp(40))
        w_help.bind(on_release=lambda x: show_help("본인의 몸무게(kg)를 입력"))
        w_box.add_widget(self.weight_input); w_box.add_widget(w_help)

        # 성별
        g_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.gender_spinner = Spinner(text="남성", values=["남성", "여성"])
        g_help = Button(text='?', size_hint_x=None, width=dp(40))
        g_help.bind(on_release=lambda x: show_help("남성은 분포용적 0.71, 여성은 0.58 사용"))
        g_box.add_widget(self.gender_spinner); g_box.add_widget(g_help)

        # 주종
        d_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.drink_spinner = Spinner(text="소주", values=list(DRINKS.keys()))
        self.drink_spinner.bind(text=self.update_drink_defaults)
        d_help = Button(text='?', size_hint_x=None, width=dp(40))
        d_help.bind(on_release=lambda x: show_help("마신 술 종류 선택. 직접입력 가능"))
        d_box.add_widget(self.drink_spinner); d_box.add_widget(d_help)

        # 용량
        vol_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.volume_input = TextInput(hint_text='용량(ml)', multiline=False)
        vol_help = Button(text='?', size_hint_x=None, width=dp(40))
        vol_help.bind(on_release=lambda x: show_help("마신 양(ml) 입력"))
        vol_box.add_widget(self.volume_input); vol_box.add_widget(vol_help)

        # 도수
        abv_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.abv_input = TextInput(hint_text='도수(%)', multiline=False)
        abv_help = Button(text='?', size_hint_x=None, width=dp(40))
        abv_help.bind(on_release=lambda x: show_help("술의 알코올 도수(%)"))
        abv_box.add_widget(self.abv_input); abv_box.add_widget(abv_help)

        # 경과 시간
        time_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.hours_input = TextInput(hint_text='경과 시간(h)', multiline=False)
        t_help = Button(text='?', size_hint_x=None, width=dp(40))
        t_help.bind(on_release=lambda x: show_help("마신 후 경과한 시간(시간 단위)"))
        time_box.add_widget(self.hours_input); time_box.add_widget(t_help)

        # 계산 버튼 & 결과
        calc_btn = Button(text='계산', size_hint_y=None, height=dp(40))
        calc_btn.bind(on_release=self.calc_widmark)
        self.result_label = Label(text='결과가 여기에 표시됩니다.', size_hint_y=None, height=dp(80))

        for item in [w_box, g_box, d_box, vol_box, abv_box, time_box, calc_btn, self.result_label]:
            box.add_widget(item)
        layout.add_widget(box)
        layout.text = 'Widmark'
        return layout

    def update_drink_defaults(self, spinner, text):
        vol, abv = DRINKS[text]
        self.volume_input.text = str(vol) if vol else ""
        self.abv_input.text = str(abv) if abv else ""

    def calc_widmark(self, instance):
        try:
            weight = float(self.weight_input.text)
            volume = float(self.volume_input.text)
            abv = float(self.abv_input.text)
            hours = float(self.hours_input.text)
            vd = 0.71 if self.gender_spinner.text == "남성" else 0.58
            ebac, bac_percent = widmark_bac(weight, volume, abv, hours, vd)

            if bac_percent >= 0.08:
                status = "면허취소 기준 초과"
            elif bac_percent >= 0.03:
                status = "면허정지 구간"
            else:
                status = "무효"

            self.result_label.text = f"EBAC: {ebac:.4f} g/L\nBAC: {bac_percent*100:.2f}%\n상태: {status}"
        except:
            self.result_label.text = "입력값을 확인하세요."

    # ===== Hofmann 탭 =====
    def make_hofmann_tab(self):
        layout = ScrollView()
        box = BoxLayout(orientation='vertical', padding=10, spacing=10, size_hint_y=None)
        box.bind(minimum_height=box.setter('height'))

        # 속도
        spd_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.h_speed = TextInput(hint_text='속도(km/h)', multiline=False)
        spd_help = Button(text='?', size_hint_x=None, width=dp(40))
        spd_help.bind(on_release=lambda x: show_help("주행 속도(km/h)"))
        spd_box.add_widget(self.h_speed); spd_box.add_widget(spd_help)

        # 반응 시간
        rt_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.h_reaction = TextInput(hint_text='반응시간(s)', multiline=False)
        rt_help = Button(text='?', size_hint_x=None, width=dp(40))
        rt_help.bind(on_release=lambda x: show_help("운전자가 제동 페달을 밟기까지 걸리는 시간(초)"))
        rt_box.add_widget(self.h_reaction); rt_box.add_widget(rt_help)

        # 마찰 계수
        mu_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.h_mu = TextInput(hint_text='마찰계수', multiline=False)
        mu_help = Button(text='?', size_hint_x=None, width=dp(40))
        mu_help.bind(on_release=lambda x: show_help("노면의 마찰 계수(아스팔트 약 0.7~0.8, 빙판 약 0.1)"))
        mu_box.add_widget(self.h_mu); mu_box.add_widget(mu_help)

        # 계산
        calc_btn = Button(text='계산', size_hint_y=None, height=dp(40))
        calc_btn.bind(on_release=self.calc_hofmann)
        self.h_result = Label(text='결과가 여기에 표시됩니다.', size_hint_y=None, height=dp(80))

        for item in [spd_box, rt_box, mu_box, calc_btn, self.h_result]:
            box.add_widget(item)
        layout.add_widget(box)
        layout.text = 'Hofmann'
        return layout

    def calc_hofmann(self, instance):
        try:
            speed = float(self.h_speed.text)
            reaction = float(self.h_reaction.text)
            mu = float(self.h_mu.text)
            dist = hofmann_calc(speed, reaction, mu)
            self.h_result.text = f"총 제동거리: {dist:.2f} m"
        except:
            self.h_result.text = "입력값을 확인하세요."

    # ===== Leibniz 탭 =====
    def make_leibniz_tab(self):
        layout = ScrollView()
        box = BoxLayout(orientation='vertical', padding=10, spacing=10, size_hint_y=None)
        box.bind(minimum_height=box.setter('height'))

        # 힘
        f_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.l_force = TextInput(hint_text='힘(N)', multiline=False)
        f_help = Button(text='?', size_hint_x=None, width=dp(40))
        f_help.bind(on_release=lambda x: show_help("작용하는 힘(N)"))
        f_box.add_widget(self.l_force); f_box.add_widget(f_help)

        # 거리
        d_box = BoxLayout(size_hint_y=None, height=dp(40))
        self.l_distance = TextInput(hint_text='거리(m)', multiline=False)
        d_help = Button(text='?', size_hint_x=None, width=dp(40))
        d_help.bind(on_release=lambda x: show_help("힘이 작용한 거리(m)"))
        d_box.add_widget(self.l_distance); d_box.add_widget(d_help)

        # 계산
        calc_btn = Button(text='계산', size_hint_y=None, height=dp(40))
        calc_btn.bind(on_release=self.calc_leibniz)
        self.l_result = Label(text='결과가 여기에 표시됩니다.', size_hint_y=None, height=dp(80))

        for item in [f_box, d_box, calc_btn, self.l_result]:
            box.add_widget(item)
        layout.add_widget(box)
        layout.text = 'Leibniz'
        return layout

    def calc_leibniz(self, instance):
        try:
            force = float(self.l_force.text)
            distance = float(self.l_distance.text)
            energy = leibniz_calc(force, distance)
            self.l_result.text = f"일(E): {energy:.2f} J"
        except:
            self.l_result.text = "입력값을 확인하세요."

# ===== 앱 실행 =====
class MyApp(App):
    def build(self):
        return MainTabs()

if __name__ == '__main__':
    MyApp().run()
