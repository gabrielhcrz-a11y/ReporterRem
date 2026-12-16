import sqlite3
import json
import urllib.parse
import webbrowser
import traceback
import os
import shutil
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.image import Image
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line
from kivy.utils import platform

CAMINHO_DB = 'relatorios_rem_interno.db'
CAMINHO_LOGO = 'logo.png'


def valor_ou_na(texto):
    if texto is None:
        return "N/A"
    texto_limpo = str(texto).strip()
    return texto_limpo if texto_limpo else "N/A"


def solicitar_permissoes_android():
    if platform == 'android':
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([
                Permission.WRITE_EXTERNAL_STORAGE,
                Permission.READ_EXTERNAL_STORAGE
            ])
        except Exception:
            pass


def copiar_para_downloads_android(caminho_origem, nome_arquivo, mime_type):
    if platform != 'android':
        return caminho_origem, 'carpeta interna'

    try:
        from jnius import autoclass
        BuildVersion = autoclass('android.os.Build$VERSION')
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        context = PythonActivity.mActivity

        if BuildVersion.SDK_INT >= 29:
            ContentValues = autoclass('android.content.ContentValues')
            MediaStoreDownloads = autoclass('android.provider.MediaStore$Downloads')
            MediaColumns = autoclass('android.provider.MediaStore$MediaColumns')
            Environment = autoclass('android.os.Environment')

            resolver = context.getContentResolver()
            values = ContentValues()
            values.put(MediaColumns.DISPLAY_NAME, nome_arquivo)
            values.put(MediaColumns.MIME_TYPE, mime_type)
            values.put(MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS)

            uri = resolver.insert(MediaStoreDownloads.EXTERNAL_CONTENT_URI, values)
            if uri is not None:
                output_stream = resolver.openOutputStream(uri)
                with open(caminho_origem, 'rb') as f:
                    while True:
                        bloco = f.read(65536)
                        if not bloco:
                            break
                        output_stream.write(bloco)
                output_stream.flush()
                output_stream.close()
                return nome_arquivo, 'Download'
    except Exception:
        pass

    try:
        from jnius import autoclass
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        context = PythonActivity.mActivity
        ext_dir = context.getExternalFilesDir(None)
        if ext_dir is not None:
            pasta = ext_dir.getAbsolutePath()
            os.makedirs(pasta, exist_ok=True)
            destino = os.path.join(pasta, nome_arquivo)
            shutil.copy2(caminho_origem, destino)
            return destino, 'Android/data/.../files'
    except Exception:
        pass

    return caminho_origem, 'carpeta interna'


def detectar_fonte_emoji():
    caminhos = [
        'emoji.ttf',
        'C:/Windows/Fonts/seguisym.ttf',
        'C:/Windows/Fonts/seguiemj.ttf',
        '/system/fonts/DejaVuSans.ttf',
    ]
    for c in caminhos:
        if os.path.exists(c):
            return c
    return 'Roboto'


FONTE_APP = detectar_fonte_emoji()


class RoundedButton(Button):
    def __init__(self, bg_color=(0.95, 0.55, 0.15, 1), radius=18, **kwargs):
        kwargs.setdefault('bold', True)
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_down = ''
        self.background_color = (0, 0, 0, 0)
        self.font_name = FONTE_APP
        self.cor_normal = bg_color
        self.cor_press = (
            max(0, bg_color[0] - 0.12),
            max(0, bg_color[1] - 0.12),
            max(0, bg_color[2] - 0.12),
            bg_color[3]
        )
        self.radius = [radius]

        with self.canvas.before:
            self._bg_color_instr = Color(*self.cor_normal)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=self.radius)

        self.bind(pos=self._atualizar_canvas, size=self._atualizar_canvas, state=self._atualizar_estado)

    def _atualizar_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    def _atualizar_estado(self, *args):
        self._bg_color_instr.rgba = self.cor_press if self.state == 'down' else self.cor_normal


class RoundedSpinner(Spinner):
    def __init__(self, bg_color=(0.95, 0.55, 0.15, 1), radius=18, **kwargs):
        kwargs.setdefault('bold', True)
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_down = ''
        self.background_color = (0, 0, 0, 0)
        self.font_name = FONTE_APP
        self.cor_normal = bg_color
        self.radius = [radius]

        with self.canvas.before:
            self._bg_color_instr = Color(*self.cor_normal)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=self.radius)

        self.bind(pos=self._atualizar_canvas, size=self._atualizar_canvas)

    def _atualizar_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size


class RoundedTextInput(TextInput):
    def __init__(self, radius=16, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_active = ''
        self.background_color = (1, 1, 1, 0)
        self.foreground_color = (0, 0, 0, 1)
        self.hint_text_color = (0.45, 0.45, 0.45, 1)
        self.cursor_color = (0.95, 0.5, 0.1, 1)
        self.font_name = FONTE_APP
        self.radius = radius

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
            Color(0, 0, 0, 1)

        with self.canvas.after:
            Color(0.75, 0.78, 0.82, 1)
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius), width=1.5)

        self.bind(pos=self._atualizar_canvas, size=self._atualizar_canvas)

    def _atualizar_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)


class BulletTextInput(RoundedTextInput):
    def __init__(self, **kwargs):
        kwargs['multiline'] = True
        super().__init__(**kwargs)

    def insert_text(self, substring, from_undo=False):
        if substring == '\n':
            return super().insert_text('\n- ', from_undo=from_undo)
        if self.text == '' and not substring.startswith('- '):
            return super().insert_text('- ' + substring, from_undo=from_undo)
        return super().insert_text(substring, from_undo=from_undo)


def iniciar_banco():
    conn = sqlite3.connect(CAMINHO_DB)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS relatorios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT,
            data TEXT,
            turno TEXT,
            cargo TEXT,
            responsavel TEXT,
            rem TEXT,
            apoio TEXT,
            ausencias TEXT,
            plan_data TEXT,
            plan_acoes TEXT,
            trabalhos TEXT,
            equipamientos TEXT
        )
    ''')
    try:
        cursor.execute("ALTER TABLE relatorios ADD COLUMN turno TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute("ALTER TABLE relatorios ADD COLUMN equipamientos TEXT DEFAULT '[]'")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()


class RelatorioManutencaoApp(App):

    def build(self):
        try:
            solicitar_permissoes_android()
            interface = self.montar_interface()
            Clock.schedule_once(self.verificar_alarmes_hoje, 0.6)
            return interface
        except Exception as e:
            root = ScrollView(size_hint=(1, 1))
            lbl_erro = Label(
                text=f"ERROR DE CÓDIGO:\n\n{traceback.format_exc()}",
                font_size=30, bold=True, color=(1, 0, 0, 1), size_hint_y=None
            )
            lbl_erro.bind(texture_size=lbl_erro.setter('size'))
            root.add_widget(lbl_erro)
            return root

    def verificar_alarmes_hoje(self, dt=None):
        try:
            hoje = datetime.now().strftime('%d/%m/%Y')
            conn = sqlite3.connect(CAMINHO_DB)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, data, tipo, responsavel, plan_acoes FROM relatorios WHERE plan_data = ? ORDER BY id DESC",
                (hoje,)
            )
            registros = cursor.fetchall()
            conn.close()

            pendentes_hoje = [r for r in registros if (r[4] or '').strip()]
            if not pendentes_hoje:
                return

            conteudo = BoxLayout(orientation='vertical', spacing=20, padding=20)
            lbl_info = Label(
                text=f"🔔 Tienes {len(pendentes_hoje)} trabajo(s) programado(s) para HOY ({hoje}):",
                size_hint_y=None, height=90, font_size=38, bold=True,
                color=(1, 0.85, 0.3, 1), halign="left", valign="middle", font_name=FONTE_APP
            )
            lbl_info.bind(size=lbl_info.setter('text_size'))
            conteudo.add_widget(lbl_info)

            scroll = ScrollView()
            lista_box = BoxLayout(orientation='vertical', spacing=15, size_hint_y=None)
            lista_box.bind(minimum_height=lista_box.setter('height'))
            scroll.add_widget(lista_box)
            conteudo.add_widget(scroll)

            btn_fechar = RoundedButton(
                text="✅ Entendido", size_hint_y=None, height=110,
                font_size=40, bold=True, bg_color=(0.1, 0.68, 0.32, 1)
            )
            conteudo.add_widget(btn_fechar)

            popup = Popup(
                title="⏰ Alarma de Trabajos Programados",
                content=conteudo, size_hint=(0.95, 0.75),
                title_size=40, title_font=FONTE_APP
            )

            for reg in pendentes_hoje:
                item_box = BoxLayout(orientation='vertical', spacing=8, size_hint_y=None, height=230)
                lbl_item = Label(
                    text=f"📅 Del reporte: {reg[1]} | {reg[2]}\n📝 {reg[4].strip()}",
                    size_hint_y=None, height=130, font_size=34, bold=True,
                    color=(1, 1, 1, 1), halign="left", valign="top", font_name=FONTE_APP
                )
                lbl_item.bind(size=lbl_item.setter('text_size'))
                btn_abrir = RoundedButton(
                    text="📂 Abrir Reporte", size_hint_y=None, height=90,
                    font_size=36, bold=True, bg_color=(0.95, 0.55, 0.15, 1)
                )
                btn_abrir.bind(on_press=lambda x, r_id=reg[0]: self.carregar_registro(r_id, popup))
                item_box.add_widget(lbl_item)
                item_box.add_widget(btn_abrir)
                lista_box.add_widget(item_box)

            btn_fechar.bind(on_press=popup.dismiss)
            popup.open()
        except Exception:
            pass

    def montar_interface(self):
        iniciar_banco()
        self.id_atual = None

        Window.clearcolor = (1, 1, 1, 1)
        Window.softinput_mode = "below_target"

        root = ScrollView(size_hint=(1, 1))
        with root.canvas.before:
            Color(1, 1, 1, 1)
            self._root_bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos=lambda inst, val: setattr(self._root_bg, 'pos', val),
            size=lambda inst, val: setattr(self._root_bg, 'size', val)
        )

        self.layout = BoxLayout(orientation='vertical', padding=40, spacing=30, size_hint_y=None)
        self.layout.bind(minimum_height=self.layout.setter('height'))
        with self.layout.canvas.before:
            Color(1, 1, 1, 1)
            self._layout_bg = Rectangle(pos=self.layout.pos, size=self.layout.size)
        self.layout.bind(
            pos=lambda inst, val: setattr(self._layout_bg, 'pos', val),
            size=lambda inst, val: setattr(self._layout_bg, 'size', val)
        )

        def titulo_empresa(texto):
            lbl = Label(text=texto, size_hint_y=None, height=55, font_size=44, bold=True, color=(0.2, 0.2, 0.2, 1), font_name=FONTE_APP)
            self.layout.add_widget(lbl)

        def titulo(texto):
            lbl = Label(text=texto, size_hint_y=None, height=105, font_size=54, bold=True, color=(0.92, 0.45, 0.08, 1), font_name=FONTE_APP)
            self.layout.add_widget(lbl)

        def subtitulo(texto):
            lbl = Label(text=texto, size_hint_y=None, height=85, font_size=46, bold=True, color=(0.92, 0.52, 0.12, 1), font_name=FONTE_APP)
            self.layout.add_widget(lbl)

        def criar_campo(titulo_texto, altura_input=130, multilinhas=False):
            box = BoxLayout(orientation='vertical', size_hint_y=None, height=altura_input + 65, spacing=10)
            lbl = Label(text=titulo_texto, size_hint_y=None, height=55, font_size=40, bold=True, color=(0.1, 0.1, 0.1, 1), halign="left", valign="bottom", font_name=FONTE_APP)
            lbl.bind(size=lbl.setter('text_size'))
            box.add_widget(lbl)
            campo = RoundedTextInput(
                size_hint_y=None, height=altura_input, font_size=48,
                multiline=multilinhas, padding=[24, 24, 24, 24]
            )
            box.add_widget(campo)
            self.layout.add_widget(box)
            return campo

        def criar_seletor_data(titulo_texto, valor_inicial=None):
            box = BoxLayout(orientation='vertical', size_hint_y=None, height=195, spacing=10)
            lbl = Label(text=titulo_texto, size_hint_y=None, height=55, font_size=40, bold=True, color=(0.1, 0.1, 0.1, 1), halign="left", font_name=FONTE_APP)
            lbl.bind(size=lbl.setter('text_size'))
            box.add_widget(lbl)
            texto_btn = datetime.now().strftime('%d/%m/%Y') if valor_inicial is None else valor_inicial
            btn = RoundedButton(
                text=texto_btn, size_hint_y=None, height=130, font_size=48,
                bg_color=(0.92, 0.93, 0.95, 1), color=(0.05, 0.05, 0.05, 1), bold=True
            )
            btn.bind(on_press=self.abrir_calendario)
            box.add_widget(btn)
            self.layout.add_widget(box)
            return btn

        # --- CABEÇALHO COM LOGO ---
        if os.path.exists(CAMINHO_LOGO):
            try:
                logo_app = Image(source=CAMINHO_LOGO, size_hint_y=None, height=250)
                self.layout.add_widget(logo_app)
            except:
                pass

        titulo("📋 Reporte de Mantenimiento")

        box_tipo = BoxLayout(orientation='vertical', size_hint_y=None, height=195, spacing=10)
        lbl_tipo = Label(text="🔧 Tipo:", size_hint_y=None, height=55, font_size=40, bold=True, color=(0.1, 0.1, 0.1, 1), halign="left", font_name=FONTE_APP)
        lbl_tipo.bind(size=lbl_tipo.setter('text_size'))
        box_tipo.add_widget(lbl_tipo)
        self.spin_tipo = RoundedSpinner(
            text='Seleccione el Tipo', values=('Eléctrico', 'Mecánico', 'Utilidades/DCS'),
            size_hint_y=None, height=130, font_size=48, bold=True,
            bg_color=(0.95, 0.55, 0.15, 1), color=(1, 1, 1, 1)
        )
        box_tipo.add_widget(self.spin_tipo)
        self.layout.add_widget(box_tipo)

        self.btn_data = criar_seletor_data("📅 Fecha:")
        self.campo_turno = criar_campo("🕒 Turno:")
        self.campo_resp = criar_campo("👤 Responsable:")
        self.campo_cargo = criar_campo("👷 Cargo:")

        subtitulo("👥 Equipo Presente")
        self.campo_rem = criar_campo("🔸 REM:")
        self.campo_apoio = criar_campo("🤝 Apoyo:")
        self.campo_ausencias = criar_campo("❌ Ausencias:")

        subtitulo("🛠️ Trabajos Realizados")
        self.trabalhos_container = BoxLayout(orientation='vertical', spacing=35, size_hint_y=None)
        self.trabalhos_container.bind(minimum_height=self.trabalhos_container.setter('height'))
        self.layout.add_widget(self.trabalhos_container)

        self.lista_trabalhos = []
        self.adicionar_trabalho(None)

        btn_add = RoundedButton(text="➕ Agregar Equipo y Acción", size_hint_y=None, height=125, font_size=42, bg_color=(0.95, 0.65, 0.2, 1), color=(1, 1, 1, 1), bold=True)
        btn_add.bind(on_press=self.adicionar_trabalho)
        self.layout.add_widget(btn_add)

        self.equipamientos_container = BoxLayout(orientation='vertical', spacing=35, size_hint_y=None)
        self.equipamientos_container.bind(minimum_height=self.equipamientos_container.setter('height'))
        self.layout.add_widget(self.equipamientos_container)

        self.lista_equipamientos = []
        self.adicionar_equipamiento(None)

        btn_add_equip = RoundedButton(text="➕ Agregar Equipamiento y Acción", size_hint_y=None, height=125, font_size=42, bg_color=(0.92, 0.52, 0.12, 1), color=(1, 1, 1, 1), bold=True)
        btn_add_equip.bind(on_press=self.adicionar_equipamiento)
        self.layout.add_widget(btn_add_equip)

        subtitulo("⏳ Pendiente y Planificación")
        self.btn_plan_data = criar_seletor_data("📅 Trabajos programados:", valor_inicial="")
        self.campo_plan_acoes = criar_campo("📝 Acciones:", altura_input=240, multilinhas=True)

        self.layout.add_widget(Label(size_hint_y=None, height=20))

        box_bd = BoxLayout(orientation='horizontal', spacing=20, size_hint_y=None, height=140)
        btn_guardar = RoundedButton(text="💾 Guardar", font_size=42, bold=True, bg_color=(0.12, 0.48, 0.85, 1), color=(1, 1, 1, 1))
        btn_guardar.bind(on_press=self.guardar_registro)
        btn_procurar = RoundedButton(text="🔍 Buscar", font_size=42, bold=True, bg_color=(0.95, 0.52, 0.12, 1), color=(1, 1, 1, 1))
        btn_procurar.bind(on_press=self.abrir_busca)
        box_bd.add_widget(btn_guardar)
        box_bd.add_widget(btn_procurar)
        self.layout.add_widget(box_bd)

        box_export = BoxLayout(orientation='horizontal', spacing=20, size_hint_y=None, height=140)
        btn_gerar = RoundedButton(text="📄 Generar PDF", font_size=42, bold=True, bg_color=(0.82, 0.22, 0.18, 1), color=(1, 1, 1, 1))
        btn_gerar.bind(on_press=self.gerar_pdf)
        btn_zap = RoundedButton(text="💬 WhatsApp", font_size=42, bold=True, bg_color=(0.1, 0.68, 0.32, 1), color=(1, 1, 1, 1))
        btn_zap.bind(on_press=self.enviar_whatsapp)
        box_export.add_widget(btn_gerar)
        box_export.add_widget(btn_zap)
        self.layout.add_widget(box_export)

        btn_excel = RoundedButton(text="📊 Exportar Excel", size_hint_y=None, height=140, font_size=42, bold=True, bg_color=(0.1, 0.48, 0.26, 1), color=(1, 1, 1, 1))
        btn_excel.bind(on_press=self.exportar_excel)
        self.layout.add_widget(btn_excel)

        self.lbl_status = Label(text="✅ Listo para usar", size_hint_y=None, height=85, font_size=38, bold=True, color=(0.15, 0.15, 0.15, 1), font_name=FONTE_APP)
        self.layout.add_widget(self.lbl_status)

        lbl_dev = Label(text="Desarrollado por Gabriel Oliveira", size_hint_y=None, height=55, font_size=32, bold=True, color=(0.45, 0.45, 0.45, 1), font_name=FONTE_APP)
        self.layout.add_widget(lbl_dev)

        root.add_widget(self.layout)
        return root

    def abrir_calendario(self, botao_clicado):
        conteudo = BoxLayout(orientation='vertical', spacing=20, padding=20)
        linha_seletores = BoxLayout(orientation='horizontal', spacing=10)

        dias = [str(i).zfill(2) for i in range(1, 32)]
        meses = [str(i).zfill(2) for i in range(1, 13)]
        anos = [str(i) for i in range(2025, 2032)]

        try:
            dia_atual, mes_atual, ano_atual = botao_clicado.text.split('/')
        except:
            dia_atual, mes_atual, ano_atual = datetime.now().strftime('%d/%m/%Y').split('/')

        spin_dia = RoundedSpinner(text=dia_atual, values=dias, font_size=46, bold=True, bg_color=(0.95, 0.55, 0.15, 1), color=(1, 1, 1, 1))
        spin_mes = RoundedSpinner(text=mes_atual, values=meses, font_size=46, bold=True, bg_color=(0.95, 0.55, 0.15, 1), color=(1, 1, 1, 1))
        spin_ano = RoundedSpinner(text=ano_atual, values=anos, font_size=46, bold=True, bg_color=(0.95, 0.55, 0.15, 1), color=(1, 1, 1, 1))

        linha_seletores.add_widget(spin_dia)
        linha_seletores.add_widget(Label(text="/", size_hint_x=None, width=25, font_size=54, bold=True))
        linha_seletores.add_widget(spin_mes)
        linha_seletores.add_widget(Label(text="/", size_hint_x=None, width=25, font_size=54, bold=True))
        linha_seletores.add_widget(spin_ano)

        conteudo.add_widget(linha_seletores)
        btn_confirmar = RoundedButton(text="✅ Confirmar Fecha", size_hint_y=None, height=125, font_size=42, bold=True, bg_color=(0.1, 0.68, 0.32, 1), color=(1, 1, 1, 1))
        conteudo.add_widget(btn_confirmar)

        altura_popup = 0.45
        btn_limpar = None
        if botao_clicado == self.btn_plan_data:
            btn_limpar = RoundedButton(text="🧹 Limpiar Fecha", size_hint_y=None, height=115, font_size=40, bold=True, bg_color=(0.55, 0.58, 0.62, 1), color=(1, 1, 1, 1))
            conteudo.add_widget(btn_limpar)
            altura_popup = 0.55

        popup = Popup(title="📅 Elija la Fecha", content=conteudo, size_hint=(0.95, altura_popup), title_size=42, title_font=FONTE_APP)

        def aplicar_data(instancia):
            botao_clicado.text = f"{spin_dia.text}/{spin_mes.text}/{spin_ano.text}"
            popup.dismiss()

        def limpar_data(instancia):
            botao_clicado.text = ""
            popup.dismiss()

        btn_confirmar.bind(on_press=aplicar_data)
        if btn_limpar:
            btn_limpar.bind(on_press=limpar_data)
        popup.open()

    def adicionar_trabalho(self, instancia, val_local="", val_acao=""):
        box = BoxLayout(orientation='vertical', spacing=10, size_hint_y=None, height=480)

        lbl_local = Label(text="📍 Equipo:", size_hint_y=None, height=55, font_size=40, bold=True, color=(0.1, 0.1, 0.1, 1), halign="left", font_name=FONTE_APP)
        lbl_local.bind(size=lbl_local.setter('text_size'))
        campo_local = RoundedTextInput(text=val_local, size_hint_y=None, height=130, font_size=48, padding=[24, 24])

        lbl_acao = Label(text="⚙️ Acción:", size_hint_y=None, height=55, font_size=40, bold=True, color=(0.1, 0.1, 0.1, 1), halign="left", font_name=FONTE_APP)
        lbl_acao.bind(size=lbl_acao.setter('text_size'))
        campo_acao = BulletTextInput(text=val_acao, size_hint_y=None, height=200, font_size=48, padding=[24, 24])

        box.add_widget(lbl_local)
        box.add_widget(campo_local)
        box.add_widget(Label(size_hint_y=None, height=10))
        box.add_widget(lbl_acao)
        box.add_widget(campo_acao)

        self.trabalhos_container.add_widget(box)
        self.lista_trabalhos.append({"local": campo_local, "acao": campo_acao})

    def adicionar_equipamiento(self, instancia, val_equip="", val_acao=""):
        box = BoxLayout(orientation='vertical', spacing=10, size_hint_y=None, height=480)

        lbl_equip = Label(text="🏭 Equipamiento:", size_hint_y=None, height=55, font_size=40, bold=True, color=(0.1, 0.1, 0.1, 1), halign="left", font_name=FONTE_APP)
        lbl_equip.bind(size=lbl_equip.setter('text_size'))
        campo_equip = RoundedTextInput(text=val_equip, size_hint_y=None, height=130, font_size=48, padding=[24, 24])

        lbl_acao = Label(text="⚙️ Acción:", size_hint_y=None, height=55, font_size=40, bold=True, color=(0.1, 0.1, 0.1, 1), halign="left", font_name=FONTE_APP)
        lbl_acao.bind(size=lbl_acao.setter('text_size'))
        campo_acao = BulletTextInput(text=val_acao, size_hint_y=None, height=200, font_size=48, padding=[24, 24])

        box.add_widget(lbl_equip)
        box.add_widget(campo_equip)
        box.add_widget(Label(size_hint_y=None, height=10))
        box.add_widget(lbl_acao)
        box.add_widget(campo_acao)

        self.equipamientos_container.add_widget(box)
        self.lista_equipamientos.append({"equipamiento": campo_equip, "acao": campo_acao})

    def guardar_registro(self, instancia):
        trabalhos_json = json.dumps([{"local": t["local"].text, "acao": t["acao"].text} for t in self.lista_trabalhos])
        equipamientos_json = json.dumps([{"equipamiento": e["equipamiento"].text, "acao": e["acao"].text} for e in self.lista_equipamientos])
        conn = sqlite3.connect(CAMINHO_DB)
        cursor = conn.cursor()

        if self.id_atual is None:
            cursor.execute('''INSERT INTO relatorios (tipo, data, turno, cargo, responsavel, rem, apoio, ausencias, plan_data, plan_acoes, trabalhos, equipamientos)
                              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                           (self.spin_tipo.text, self.btn_data.text, self.campo_turno.text, self.campo_cargo.text, self.campo_resp.text,
                            self.campo_rem.text, self.campo_apoio.text, self.campo_ausencias.text,
                            self.btn_plan_data.text, self.campo_plan_acoes.text, trabalhos_json, equipamientos_json))
            self.id_atual = cursor.lastrowid
            self.lbl_status.text = "✅ ¡Nuevo reporte guardado!"
        else:
            cursor.execute('''UPDATE relatorios SET tipo=?, data=?, turno=?, cargo=?, responsavel=?, rem=?, apoio=?, ausencias=?, plan_data=?, plan_acoes=?, trabalhos=?, equipamientos=? WHERE id=?''',
                           (self.spin_tipo.text, self.btn_data.text, self.campo_turno.text, self.campo_cargo.text, self.campo_resp.text,
                            self.campo_rem.text, self.campo_apoio.text, self.campo_ausencias.text,
                            self.btn_plan_data.text, self.campo_plan_acoes.text, trabalhos_json, equipamientos_json, self.id_atual))
            self.lbl_status.text = "✅ ¡Cambios actualizados!"

        conn.commit()
        conn.close()
        self.lbl_status.color = (0.1, 0.65, 0.2, 1)

    def abrir_busca(self, instancia):
        conteudo = BoxLayout(orientation='vertical', spacing=20, padding=15)
        btn_novo = RoundedButton(text="➕ Nuevo Reporte en Blanco", size_hint_y=None, height=125, font_size=42, bold=True, bg_color=(0.1, 0.65, 0.3, 1), color=(1, 1, 1, 1))
        conteudo.add_widget(btn_novo)
        campo_filtro = RoundedTextInput(hint_text="🔍 Filtrar...", size_hint_y=None, height=110, font_size=44, multiline=False, padding=[20, 20])
        conteudo.add_widget(campo_filtro)

        scroll = ScrollView()
        lista_layout = BoxLayout(orientation='vertical', spacing=15, size_hint_y=None)
        lista_layout.bind(minimum_height=lista_layout.setter('height'))
        scroll.add_widget(lista_layout)
        conteudo.add_widget(scroll)
        popup = Popup(title="🔍 Buscar Reportes", content=conteudo, size_hint=(0.95, 0.85), title_size=44, title_font=FONTE_APP)

        def atualizar_lista(termo=""):
            lista_layout.clear_widgets()
            conn = sqlite3.connect(CAMINHO_DB)
            cursor = conn.cursor()
            if termo.strip():
                cursor.execute("SELECT id, data, responsavel, tipo FROM relatorios WHERE data LIKE ? OR responsavel LIKE ? ORDER BY id DESC", (f"%{termo}%", f"%{termo}%"))
            else:
                cursor.execute("SELECT id, data, responsavel, tipo FROM relatorios ORDER BY id DESC")
            registros = cursor.fetchall()
            conn.close()

            for reg in registros:
                linha = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=125)
                btn = RoundedButton(text=f"📄 {reg[1]} | {reg[3]} | {reg[2] or 'Sin nombre'}", size_hint_x=0.8, font_size=36, bold=True, bg_color=(0.93, 0.94, 0.96, 1), color=(0.05, 0.05, 0.05, 1))
                btn.bind(on_press=lambda x, r_id=reg[0]: self.carregar_registro(r_id, popup))

                btn_del = RoundedButton(text="🗑️", size_hint_x=0.2, font_size=42, bold=True, bg_color=(0.85, 0.18, 0.18, 1), color=(1, 1, 1, 1))
                btn_del.bind(on_press=lambda x, r_id=reg[0]: self.confirmar_exclusao(r_id, atualizar_lista, campo_filtro.text))

                linha.add_widget(btn)
                linha.add_widget(btn_del)
                lista_layout.add_widget(linha)

        campo_filtro.bind(text=lambda instance, value: atualizar_lista(value))
        atualizar_lista()

        def resetar_formulario(instancia):
            self.id_atual = None
            self.spin_tipo.text = 'Seleccione el Tipo'
            self.btn_data.text = datetime.now().strftime('%d/%m/%Y')
            self.campo_turno.text = ""
            self.campo_cargo.text = ""
            self.campo_resp.text = ""
            self.campo_rem.text = ""
            self.campo_apoio.text = ""
            self.campo_ausencias.text = ""
            self.btn_plan_data.text = ""
            self.campo_plan_acoes.text = ""
            self.trabalhos_container.clear_widgets()
            self.lista_trabalhos = []
            self.adicionar_trabalho(None)
            self.equipamientos_container.clear_widgets()
            self.lista_equipamientos = []
            self.adicionar_equipamiento(None)
            self.lbl_status.text = "🧹 Formulario limpio"
            self.lbl_status.color = (0.15, 0.15, 0.15, 1)
            popup.dismiss()

        btn_novo.bind(on_press=resetar_formulario)
        popup.open()

    def confirmar_exclusao(self, id_registro, callback_atualizar, filtro_atual):
        conteudo = BoxLayout(orientation='vertical', spacing=20, padding=20)
        conteudo.add_widget(Label(text="⚠️ ¿Eliminar este reporte?", font_size=40, bold=True, font_name=FONTE_APP))
        botoes = BoxLayout(orientation='horizontal', spacing=15, size_hint_y=None, height=115)
        btn_sim = RoundedButton(text="🗑️ Sí, Eliminar", font_size=38, bold=True, bg_color=(0.85, 0.18, 0.18, 1), color=(1, 1, 1, 1))
        btn_nao = RoundedButton(text="Cancelar", font_size=38, bold=True, bg_color=(0.45, 0.48, 0.52, 1), color=(1, 1, 1, 1))
        botoes.add_widget(btn_sim)
        botoes.add_widget(btn_nao)
        conteudo.add_widget(botoes)

        popup_conf = Popup(title="Confirmar", content=conteudo, size_hint=(0.85, 0.35), title_size=42, title_font=FONTE_APP)

        def executar_exclusao(instancia):
            conn = sqlite3.connect(CAMINHO_DB)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM relatorios WHERE id=?", (id_registro,))
            conn.commit()
            conn.close()
            if self.id_atual == id_registro:
                self.id_atual = None
            self.lbl_status.text = "🗑️ ¡Reporte eliminado!"
            self.lbl_status.color = (0.85, 0.18, 0.18, 1)
            popup_conf.dismiss()
            callback_atualizar(filtro_atual)

        btn_sim.bind(on_press=executar_exclusao)
        btn_nao.bind(on_press=popup_conf.dismiss)
        popup_conf.open()

    def carregar_registro(self, id_registro, popup):
        conn = sqlite3.connect(CAMINHO_DB)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, tipo, data, cargo, responsavel, rem, apoio, ausencias, plan_data, plan_acoes, trabalhos, turno, equipamientos FROM relatorios WHERE id=?",
            (id_registro,)
        )
        reg = cursor.fetchone()
        conn.close()

        if reg:
            self.id_atual = reg[0]
            self.spin_tipo.text = reg[1]
            self.btn_data.text = reg[2]
            self.campo_cargo.text = reg[3]
            self.campo_resp.text = reg[4]
            self.campo_rem.text = reg[5]
            self.campo_apoio.text = reg[6]
            self.campo_ausencias.text = reg[7]
            self.btn_plan_data.text = reg[8] or ""
            self.campo_plan_acoes.text = reg[9]
            self.campo_turno.text = reg[11] or ""

            self.trabalhos_container.clear_widgets()
            self.lista_trabalhos = []
            try:
                trabalhos = json.loads(reg[10])
                for t in trabalhos:
                    equip = t.get("local", t.get("equipamento", ""))
                    self.adicionar_trabalho(None, equip, t["acao"])
                if not trabalhos:
                    self.adicionar_trabalho(None)
            except:
                self.adicionar_trabalho(None)

            self.equipamientos_container.clear_widgets()
            self.lista_equipamientos = []
            try:
                equipamientos = json.loads(reg[12] or "[]")
                for e in equipamientos:
                    self.adicionar_equipamiento(None, e.get("equipamiento", ""), e.get("acao", ""))
                if not equipamientos:
                    self.adicionar_equipamiento(None)
            except:
                self.adicionar_equipamiento(None)

            self.lbl_status.text = "📂 ¡Registro cargado!"
            self.lbl_status.color = (0.1, 0.65, 0.2, 1)
            popup.dismiss()

    def exportar_excel(self, instancia):
        self.lbl_status.text = "📊 Exportando Excel..."
        try:
            import openpyxl
            conn = sqlite3.connect(CAMINHO_DB)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, tipo, data, turno, cargo, responsavel, rem, apoio, ausencias, plan_data, plan_acoes, trabalhos, equipamientos FROM relatorios ORDER BY id DESC"
            )
            registros = cursor.fetchall()
            conn.close()

            if not registros:
                self.lbl_status.text = "⚠️ No hay reportes para exportar."
                self.lbl_status.color = (0.95, 0.5, 0.1, 1)
                return

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Reportes REM"
            ws.append(["ID", "Tipo", "Fecha", "Turno", "Cargo", "Responsable", "REM", "Apoyo", "Ausencias", "Fecha Programada", "Acciones Programadas", "Equipo y Acciones", "Equipamiento y Acciones"])

            for reg in registros:
                trab_texto = ""
                try:
                    lista_t = json.loads(reg[11])
                    partes = []
                    for t in lista_t:
                        eq = t.get("local", t.get("equipamento", "")).strip()
                        ac = t.get("acao", "").strip()
                        if eq or ac:
                            partes.append(f"Equipo: {valor_ou_na(eq)} - Acción: {valor_ou_na(ac)}")
                    trab_texto = " | ".join(partes) if partes else "N/A"
                except:
                    trab_texto = valor_ou_na(reg[11])

                equip_texto = ""
                try:
                    lista_e = json.loads(reg[12] or "[]")
                    partes_e = []
                    for e in lista_e:
                        eqp = e.get("equipamiento", "").strip()
                        ac = e.get("acao", "").strip()
                        if eqp or ac:
                            partes_e.append(f"Equipamiento: {valor_ou_na(eqp)} - Acción: {valor_ou_na(ac)}")
                    equip_texto = " | ".join(partes_e) if partes_e else "N/A"
                except:
                    equip_texto = valor_ou_na(reg[12])

                ws.append([
                    reg[0],
                    valor_ou_na(reg[1]),
                    valor_ou_na(reg[2]),
                    valor_ou_na(reg[3]),
                    valor_ou_na(reg[4]),
                    valor_ou_na(reg[5]),
                    valor_ou_na(reg[6]),
                    valor_ou_na(reg[7]),
                    valor_ou_na(reg[8]),
                    valor_ou_na(reg[9]),
                    valor_ou_na(reg[10]),
                    trab_texto,
                    equip_texto
                ])

            nome_xlsx = "Historial_Reportes_REM.xlsx"
            pasta_temp = self.user_data_dir if platform == 'android' else '.'
            os.makedirs(pasta_temp, exist_ok=True)
            caminho_temp = os.path.join(pasta_temp, nome_xlsx)
            wb.save(caminho_temp)
            _, pasta_destino = copiar_para_downloads_android(
                caminho_temp,
                nome_xlsx,
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            self.lbl_status.text = f"✅ Excel guardado en {pasta_destino}"
            self.lbl_status.color = (0, 0.65, 0.2, 1)
        except Exception as erro:
            self.lbl_status.text = f"❌ Error Excel: {erro}"
            self.lbl_status.color = (1, 0, 0, 1)

    def gerar_pdf(self, instancia):
        self.lbl_status.text = "📄 Generando PDF..."
        try:
            from fpdf import FPDF
            pdf = FPDF()
            pdf.add_page()
            def texto_limpo(texto): return valor_ou_na(texto).encode('latin-1', 'ignore').decode('latin-1')

            if os.path.exists(CAMINHO_LOGO):
                try:
                    pdf.image(CAMINHO_LOGO, x=85, y=10, w=40)
                    pdf.ln(35)
                except:
                    pdf.ln(10)
            else:
                pdf.ln(10)

            pdf.set_font("Arial", 'B', 14)
            pdf.cell(190, 8, txt="REM Industries", ln=True, align='C')
            pdf.set_font("Arial", 'B', 16)
            pdf.cell(190, 10, txt="REPORTE DE MANTENIMIENTO DIARIO", ln=True, align='C')
            pdf.ln(5)

            pdf.set_font("Arial", 'B', 12)
            pdf.cell(190, 8, txt=f"Tipo: {texto_limpo(self.spin_tipo.text)}", ln=True)
            pdf.cell(190, 8, txt=f"Fecha: {texto_limpo(self.btn_data.text)}", ln=True)
            pdf.cell(190, 8, txt=f"Turno: {texto_limpo(self.campo_turno.text)}", ln=True)
            pdf.cell(190, 8, txt=f"Cargo: {texto_limpo(self.campo_cargo.text)}", ln=True)
            pdf.cell(190, 8, txt=f"Responsable: {texto_limpo(self.campo_resp.text)}", ln=True)
            pdf.ln(5)

            pdf.set_font("Arial", 'B', 14)
            pdf.cell(190, 8, txt="Equipo Presente", ln=True)
            pdf.set_font("Arial", '', 12)
            pdf.cell(190, 8, txt=f"REM: {texto_limpo(self.campo_rem.text)}", ln=True)
            pdf.cell(190, 8, txt=f"Apoyo: {texto_limpo(self.campo_apoio.text)}", ln=True)
            pdf.cell(190, 8, txt=f"Ausencias: {texto_limpo(self.campo_ausencias.text)}", ln=True)
            pdf.ln(5)

            pdf.set_font("Arial", 'B', 14)
            pdf.cell(190, 8, txt="Trabajos Realizados", ln=True)
            tem_trabalho = False
            for item in self.lista_trabalhos:
                loc_raw = item["local"].text.strip()
                ac_raw = item["acao"].text.strip()
                if loc_raw or ac_raw:
                    tem_trabalho = True
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(190, 8, txt="Equipo:", ln=True)
                    pdf.set_font("Arial", '', 12)
                    pdf.multi_cell(0, 8, txt=texto_limpo(loc_raw))
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(190, 8, txt="Accion:", ln=True)
                    pdf.set_font("Arial", '', 12)
                    pdf.multi_cell(0, 8, txt=texto_limpo(ac_raw))
                    pdf.ln(3)

            for item in self.lista_equipamientos:
                eqp_raw = item["equipamiento"].text.strip()
                ac_raw = item["acao"].text.strip()
                if eqp_raw or ac_raw:
                    tem_trabalho = True
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(190, 8, txt="Equipamiento:", ln=True)
                    pdf.set_font("Arial", '', 12)
                    pdf.multi_cell(0, 8, txt=texto_limpo(eqp_raw))
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(190, 8, txt="Accion:", ln=True)
                    pdf.set_font("Arial", '', 12)
                    pdf.multi_cell(0, 8, txt=texto_limpo(ac_raw))
                    pdf.ln(3)

            if not tem_trabalho:
                pdf.set_font("Arial", '', 12)
                pdf.cell(190, 8, txt="N/A", ln=True)

            pdf.ln(5)
            pdf.set_font("Arial", 'B', 14)
            pdf.cell(190, 8, txt="Pendiente y Planificacion", ln=True)
            pdf.set_font("Arial", '', 12)
            pdf.cell(190, 8, txt=f"Programado para el dia: {texto_limpo(self.btn_plan_data.text)}", ln=True)
            pdf.multi_cell(0, 8, txt=f"Acciones: {texto_limpo(self.campo_plan_acoes.text)}")

            nome_arq = f"Reporte_Turno_{self.btn_data.text.replace('/', '-')}.pdf"
            pasta_temp = self.user_data_dir if platform == 'android' else '.'
            os.makedirs(pasta_temp, exist_ok=True)
            caminho_temp = os.path.join(pasta_temp, nome_arq)
            pdf.output(caminho_temp)
            _, pasta_destino = copiar_para_downloads_android(
                caminho_temp,
                nome_arq,
                'application/pdf'
            )
            self.lbl_status.text = f"✅ PDF guardado en {pasta_destino}"
            self.lbl_status.color = (0, 0.65, 0.2, 1)
        except Exception as erro:
            self.lbl_status.text = f"❌ Error en el PDF: {erro}"
            self.lbl_status.color = (1, 0, 0, 1)

    def enviar_whatsapp(self, instancia):
        self.lbl_status.text = "💬 Abriendo WhatsApp..."

        texto = f"🏢 *REM Industries*\n"
        texto += f"📋 *REPORTE DE MANTENIMIENTO DIARIO*\n\n"

        texto += f"🔧 *Tipo:* {valor_ou_na(self.spin_tipo.text)}\n"
        texto += f"📅 *Fecha:* {valor_ou_na(self.btn_data.text)}\n"
        texto += f"🕒 *Turno:* {valor_ou_na(self.campo_turno.text)}\n"
        texto += f"👷 *Cargo:* {valor_ou_na(self.campo_cargo.text)}\n"
        texto += f"👤 *Responsable:* {valor_ou_na(self.campo_resp.text)}\n\n"

        texto += f"👥 *EQUIPO PRESENTE*\n🔸 *REM:* {valor_ou_na(self.campo_rem.text)}\n🤝 *Apoyo:* {valor_ou_na(self.campo_apoio.text)}\n❌ *Ausencias:* {valor_ou_na(self.campo_ausencias.text)}\n\n"
        texto += f"🛠️ *TRABAJOS REALIZADOS*\n\n"

        tem_trabalho = False
        for item in self.lista_trabalhos:
            loc = item['local'].text.strip()
            ac = item['acao'].text.strip()
            if loc or ac:
                tem_trabalho = True
                texto += f"📍 *Equipo:*\n{valor_ou_na(loc)}\n\n⚙️ *Acción:*\n{valor_ou_na(ac)}\n\n"

        for item in self.lista_equipamientos:
            eqp = item['equipamiento'].text.strip()
            ac = item['acao'].text.strip()
            if eqp or ac:
                tem_trabalho = True
                texto += f"🏭 *Equipamiento:*\n{valor_ou_na(eqp)}\n\n⚙️ *Acción:*\n{valor_ou_na(ac)}\n\n"

        if not tem_trabalho:
            texto += "N/A\n\n"

        texto += f"⏳ *PENDIENTE Y PLANIFICACIÓN*\n📅 *Fecha:* {valor_ou_na(self.btn_plan_data.text)}\n📝 *Acciones:*\n{valor_ou_na(self.campo_plan_acoes.text)}\n"

        texto_codificado = urllib.parse.quote(texto)
        webbrowser.open(f"https://wa.me/?text={texto_codificado}")


if __name__ == "__main__":
    RelatorioManutencaoApp().run()
