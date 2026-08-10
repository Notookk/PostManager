from aiogram.fsm.state import State, StatesGroup


class PostFSM(StatesGroup):
    media = State()
    confirm_media = State()
    caption_menu = State()
    buttons_menu = State()
    button_input = State()
    name = State()
    action = State()
    channel = State()
    schedule_time = State()
    confirm = State()


class ChannelFSM(StatesGroup):
    waiting_channel = State()
