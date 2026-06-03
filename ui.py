import streamlit as st
from logic import *
from PIL import Image
import os
import sqlite3

# ---------- НАСТРОЙКА СТРАНИЦЫ ----------
st.set_page_config(page_title="Благотворительный обмен", layout="centered")

# ---------- ЗАГРУЗКА CSS ----------
with open("style.css") as css_file:
    st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)

# ---------- CSS ДЛЯ ФИКСАЦИИ КНОПОК ВНИЗУ ----------
st.markdown("""
<style>
/* Центрирование всех заголовков */
h1, h2, h3, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stHeader, .stSubheader {
    text-align: center !important;
}

/* Основной контент - отступ снизу для кнопок */
.block-container {
    padding-bottom: 100px !important;
}

/* Контейнер с кнопками */
.fixed-bottom-buttons {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background: rgba(255, 255, 255, 0.95);
    padding: 12px 20px;
    border-top: 2px solid #ddd;
    box-shadow: 0 -2px 15px rgba(0,0,0,0.1);
    z-index: 999;
    backdrop-filter: blur(10px);
}

/* Стили для кнопок в фиксированном блоке */
.fixed-bottom-buttons button {
    background-color: #4CAF50;
    color: white;
    font-weight: bold;
    border-radius: 12px;
    border: none;
    padding: 10px 0;
    transition: 0.3s;
}

.fixed-bottom-buttons button:hover {
    background-color: #45a049;
    transform: scale(1.02);
}
</style>
""", unsafe_allow_html=True)

# ---------- ИНИЦИАЛИЗАЦИЯ СОСТОЯНИЯ ----------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.current_user = None
    st.session_state.current_page = "feed"
    st.session_state.show_create_success = False
    st.session_state.show_booking_success = False
    st.session_state.show_approval_success = False
    st.session_state.show_close_success = False
    st.session_state.last_item_title = ""
    st.session_state.last_booking_info = None
    st.session_state.last_closed_item = ""
    st.session_state.show_admin_password = False
    st.session_state.admin_mode = False

# =====================================================
# ЭКРАН ВХОДА / РЕГИСТРАЦИИ
# =====================================================
if not st.session_state.logged_in:
    st.markdown("""
<div class="main-title">Shareable</div>
<div class="sub-title">сервис обмена вещами</div>
""", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔐 Вход", "📝 Регистрация"])

    with tab1:
        st.subheader("Вход в систему")
        login_input = st.text_input("Логин", key="login_input_1")
        password_input = st.text_input("Пароль", type="password", key="password_input_1")
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("Войти", key="login_btn", type="primary", use_container_width=True):
                if login_input and password_input:
                    success, user = login_user(login_input, password_input)
                    if success:
                        st.session_state.logged_in = True
                        st.session_state.current_user = user
                        st.rerun()
                    else:
                        st.error("Неверный логин или пароль")
                else:
                    st.error("Заполните все поля")

    with tab2:
        st.subheader("Регистрация")
        reg_login = st.text_input("Логин", key="reg_login_1")
        reg_name = st.text_input("Имя", key="reg_name_1")
        reg_phone = st.text_input("Телефон", key="reg_phone_1")
        reg_password = st.text_input("Пароль", type="password", key="reg_password_1")
        reg_password2 = st.text_input("Повторите пароль", type="password", key="reg_password2_1")
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("Зарегистрироваться", key="reg_btn", type="primary", use_container_width=True):
                if reg_login and reg_name and reg_phone and reg_password:
                    if reg_password == reg_password2:
                        success, msg = register_user(reg_login, reg_name, reg_phone, reg_password)
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.error("Пароли не совпадают")
                else:
                    st.error("Все поля обязательны")

# =====================================================
# ОСНОВНОЕ ПРИЛОЖЕНИЕ (ПОСЛЕ ВХОДА)
# =====================================================
else:
    current_user = st.session_state.current_user
    
    # Кнопка админа
    if current_user.get('is_admin', 0) == 1:
        col1, col2, col3 = st.columns(3)
        with col2:
            if st.button("👑 АДМИН", key="admin_btn", use_container_width=True):
                st.session_state.show_admin_password = True
                st.rerun()

    # Окно ввода пароля админа
    if st.session_state.get('show_admin_password', False):
        st.markdown("---")
        st.subheader("🔐 Вход в панель администратора")
        admin_password = st.text_input("Введите пароль администратора", type="password", key="admin_pass")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("Подтвердить", key="confirm_admin", use_container_width=True):
                if admin_password == "admin":
                    st.session_state.admin_mode = True
                    st.session_state.show_admin_password = False
                    st.rerun()
                else:
                    st.error("Неверный пароль")
        with col3:
            if st.button("Отмена", key="cancel_admin", use_container_width=True):
                st.session_state.show_admin_password = False
                st.rerun()
        st.markdown("---")

    # Окна успеха
    if st.session_state.show_create_success:
        st.markdown("## ✅ ЗАЯВКА ОДОБРЕНА!")
        st.balloons()
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.success(f"🎁 Ваша вещь **«{st.session_state.last_item_title}**» успешно выставлена на обмен!")
            st.markdown("---")
            st.write("📌 Теперь другие пользователи могут её увидеть в ленте")
            st.write("📌 Когда кто-то захочет забронировать — вы получите уведомление")
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("📦 Перейти в ленту", key="goto_feed", use_container_width=True):
                st.session_state.show_create_success = False
                st.session_state.current_page = "feed"
                st.rerun()
        with col_btn2:
            if st.button("➕ Добавить ещё", key="add_more", use_container_width=True):
                st.session_state.show_create_success = False
                st.rerun()
        st.stop()

    if st.session_state.show_booking_success:
        st.markdown("## 📨 ЗАЯВКА ОТПРАВЛЕНА!")
        st.balloons()
        info = st.session_state.last_booking_info
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.success(f"✅ Вы отправили заявку на **«{info['item_title']}**»")
            st.markdown("---")
            st.write(f"📞 Владелец: **{info['owner_name']}**")
            st.write(f"📞 Телефон для связи: `{info['owner_phone']}`")
            st.markdown("---")
            st.info("⏳ Ожидайте одобрения владельца.")
        if st.button("📦 Вернуться в ленту", key="back_to_feed", use_container_width=True):
            st.session_state.show_booking_success = False
            st.session_state.last_booking_info = None
            st.rerun()
        st.stop()

    if st.session_state.show_approval_success:
        st.markdown("## 🎉 ОБМЕН ПОДТВЕРЖДЁН!")
        st.balloons()
        st.snow()
        info = st.session_state.last_booking_info
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.success(f"✅ Вы подтвердили обмен вещи **«{info['item_title']}**»")
            st.markdown("---")
            st.write("🤝 **Свяжитесь с получателем:**")
            st.write(f"Имя: **{info['booker_name']}**")
            st.write(f"📞 Телефон: `{info['booker_phone']}`")
        if st.button("📦 Перейти в ленту", key="back_to_feed_2", use_container_width=True):
            st.session_state.show_approval_success = False
            st.session_state.last_booking_info = None
            st.rerun()
        st.stop()

    if st.session_state.show_close_success:
        st.markdown("## 🔒 ЗАЯВКА ЗАКРЫТА!")
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.success(f"Ваша заявка **«{st.session_state.last_closed_item}**» закрыта")
            st.markdown("---")
            st.write("Вещь больше не отображается в ленте")
            st.write("Вы можете создать новую заявку в любое время")
        if st.button("📦 Перейти к моим заявкам", key="goto_my_items", use_container_width=True):
            st.session_state.show_close_success = False
            st.session_state.current_page = "my_items"
            st.rerun()
        st.stop()

    # Панель администратора
    if st.session_state.get('admin_mode', False):
        st.markdown("---")
        st.header("🛡️ Панель администратора")
        st.warning("Вы вошли в режим администратора. Вы можете удалять неподобающие объявления.")
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT items.id, items.title, items.category, items.wanted, items.status, items.created_at,
                   users.name, users.login
            FROM items
            JOIN users ON items.user_id = users.id
            ORDER BY items.created_at DESC
        ''')
        all_items = cursor.fetchall()
        conn.close()
        
        if not all_items:
            st.info("Нет объявлений в системе")
        else:
            for item in all_items:
                with st.container(border=True):
                    st.write(f"**{item[1]}**")
                    st.write(f"Категория: {item[2]} |Хочет: {item[3]}")
                    st.write(f"Автор: {item[6]} (@{item[7]})")
                    st.write(f"📌 Статус: {item[4]} | 📅 Создано: {item[5]}")
                    if st.button(f"🗑️ Удалить объявление", key=f"admin_del_{item[0]}"):
                        success, msg = admin_delete_item(item[0], st.session_state.current_user["id"])
                        if success:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    st.divider()
        
        if st.button("🚪 Выйти из режима администратора", key="exit_admin", use_container_width=True):
            st.session_state.admin_mode = False
            st.rerun()
        st.markdown("---")

    # =====================================================
    # ОСНОВНОЙ КОНТЕНТ
    # =====================================================
    
    # Лента
    if st.session_state.current_page == "feed":
        st.header("📦 Лента")

        pending = get_pending_bookings_for_owner(st.session_state.current_user["id"])
        if pending:
            st.subheader("📨 Вам пришли заявки на бронирование:")
            for p in pending:
                with st.container(border=True):
                    st.write(f"**Вещь:** {p['item_title']}")
                    st.write(f"**Заявитель:** {p['booker_name']} ({p['booker_phone']})")
                    col_ok, col_cancel = st.columns(2)
                    with col_ok:
                        if st.button(f"✅ Одобрить", key=f"approve_{p['booking_id']}"):
                            success, msg, info = approve_booking(p['booking_id'], st.session_state.current_user["id"])
                            if success:
                                st.session_state.last_booking_info = info
                                st.session_state.show_approval_success = True
                                st.rerun()
                            else:
                                st.error(msg)
                    with col_cancel:
                        if st.button(f"❌ Отклонить", key=f"reject_{p['booking_id']}"):
                            cancel_booking(p['booking_id'], st.session_state.current_user["id"], is_owner=True)
                            st.success("Заявка отклонена")
                            st.rerun()
                    st.divider()

        items = get_all_active_items()
        if not items:
            st.info("📭 Пока нет доступных вещей. Создайте первую заявку!")
        else:
            for item in items:
                with st.container(border=True):
                    if item.get('photo') and os.path.exists(item['photo']):
                        try:
                            image = Image.open(item['photo'])
                            st.image(image, width=200)
                        except:
                            pass
                    st.write(f"**{item['title']}**")
                    st.write(f"Категория: {item['category']}")
                    st.write(f"Хочет: {item['wanted']}")
                    st.write(f"Владелец: {item['owner_name']} | 📞 {item['owner_phone']}")
                    if st.button(f"🔖 Забронировать", key=f"book_{item['id']}"):
                        success, result = create_booking(item['id'], st.session_state.current_user["id"])
                        if success:
                            st.session_state.last_booking_info = {
                                "item_title": item['title'],
                                "owner_name": item['owner_name'],
                                "owner_phone": item['owner_phone']
                            }
                            st.session_state.show_booking_success = True
                            st.rerun()
                        else:
                            st.error(result)
                    st.divider()

    # Мои заявки
    elif st.session_state.current_page == "my_items":
        st.header("📋 Мои заявки")
        my_items = get_my_items(st.session_state.current_user["id"])
        if not my_items:
            st.info("📭 У вас пока нет созданных заявок")
        else:
            for item in my_items:
                with st.container(border=True):
                    if item.get('photo') and os.path.exists(item['photo']):
                        try:
                            image = Image.open(item['photo'])
                            st.image(image, width=150)
                        except:
                            pass
                    if item['status'] == 'active':
                        status_icon = "🟢"
                        status_text = "Активна"
                    elif item['status'] == 'pending':
                        status_icon = "🟡"
                        status_text = f"Ожидает (заявок: {item['booking_count']})"
                    elif item['status'] == 'booked':
                        status_icon = "🔵"
                        status_text = "Забронирована"
                    else:
                        status_icon = "⚪"
                        status_text = "Закрыта"
                    st.write(f"{status_icon} **{item['title']}**")
                    st.write(f"Категория: {item['category']}")
                    st.write(f"Хочет: {item['wanted']}")
                    st.write(f"📌 Статус: {status_text}")
                    st.write(f"📅 Создано: {item['created_at']}")
                    if item['status'] == 'active':
                        if st.button(f"🔒 Закрыть заявку", key=f"close_{item['id']}"):
                            success, msg = close_my_item(item['id'], st.session_state.current_user["id"])
                            if success:
                                st.session_state.last_closed_item = item['title']
                                st.session_state.show_close_success = True
                                st.rerun()
                            else:
                                st.error(msg)
                    st.divider()

    # Создать заявку
    elif st.session_state.current_page == "create":
        st.header("➕ Создание заявки")
        with st.form("create_item_form"):
            title = st.text_input("Название вещи", placeholder="Например: куртка, книга, велосипед")
            category = st.text_input("Категория", placeholder="Например: одежда, книги, техника")
            wanted = st.text_input("Что хотите получить в обмен", placeholder="Например: книгу, шапку")
            photo = st.file_uploader("📸 Фото вещи (необязательно)", type=['jpg', 'jpeg', 'png', 'gif'])
            submitted = st.form_submit_button("Выставить", type="primary")
            if submitted:
                if title and category and wanted:
                    item_id = add_item(st.session_state.current_user["id"], title, category, wanted, None)
                    if photo is not None:
                        photo_path = save_photo(photo, item_id)
                        if photo_path:
                            conn = sqlite3.connect(DB_PATH)
                            cursor = conn.cursor()
                            cursor.execute('UPDATE items SET photo = ? WHERE id = ?', (photo_path, item_id))
                            conn.commit()
                            conn.close()
                    st.session_state.last_item_title = title
                    st.session_state.show_create_success = True
                    st.rerun()
                else:
                    st.error("❌ Заполните все поля")

    # =====================================================
    # ФИКСИРОВАННЫЕ КНОПКИ ВНИЗУ
    # =====================================================
    st.markdown('<div class="fixed-bottom-buttons">', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📦 ЛЕНТА", key="nav_feed", use_container_width=True,
                     type="primary" if st.session_state.current_page == "feed" else "secondary"):
            st.session_state.current_page = "feed"
            st.rerun()
    with col2:
        if st.button("📋 МОИ ЗАЯВКИ", key="nav_my_items", use_container_width=True,
                     type="primary" if st.session_state.current_page == "my_items" else "secondary"):
            st.session_state.current_page = "my_items"
            st.rerun()
    with col3:
        if st.button("➕ СОЗДАТЬ", key="nav_create", use_container_width=True,
                     type="primary" if st.session_state.current_page == "create" else "secondary"):
            st.session_state.current_page = "create"
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)