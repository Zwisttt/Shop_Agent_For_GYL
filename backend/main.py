from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Generator

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel, Field


APP_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(Path(__file__).resolve().parent / ".env")
DEFAULT_DB_PATH = APP_ROOT / "backend" / "data" / "gyl.db"
DB_PATH = Path(os.getenv("GYL_DATABASE_PATH", str(DEFAULT_DB_PATH))).expanduser()
TOKEN_SECRET = os.getenv("GYL_TOKEN_SECRET", "gyl-local-development-secret")
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("GYL_CORS_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]

REPORT_FIELDS = (
    "new_visitor_count",
    "new_deal_amount",
    "new_upgrade_amount",
    "invite_count",
    "old_consume_count",
    "old_renew_count",
    "old_renew_amount",
    "outreach_count",
    "new_wechat_count",
    "video_publish_count",
    "douyin_review_count",
    "meituan_review_count",
)

ROLE_NAMES = {
    1: "员工",
    2: "店长",
    3: "小团队长",
    4: "团队长",
    5: "股东",
    6: "老大",
    7: "管理员",
}


def row_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row else None


@contextmanager
def db() -> Generator[sqlite3.Connection, None, None]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def hash_password(password: str) -> str:
    return hashlib.sha256(f"gyl::{password}".encode()).hexdigest()


def encode_token(user_id: int) -> str:
    payload = {"uid": user_id, "exp": int(time.time()) + 60 * 60 * 24 * 7}
    raw = json.dumps(payload, separators=(",", ":")).encode()
    encoded = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    signature = hmac.new(TOKEN_SECRET.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return f"{encoded}.{signature}"


def decode_token(token: str) -> dict[str, Any]:
    try:
        encoded, signature = token.rsplit(".", 1)
        expected = hmac.new(TOKEN_SECRET.encode(), encoded.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("signature")
        padding = "=" * (-len(encoded) % 4)
        payload = json.loads(base64.urlsafe_b64decode(encoded + padding))
        if payload["exp"] < int(time.time()):
            raise ValueError("expired")
        return payload
    except (ValueError, KeyError, json.JSONDecodeError):
        raise HTTPException(status_code=401, detail="登录已失效，请重新登录")


def init_database() -> None:
    schema = """
    CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        level INTEGER NOT NULL UNIQUE
    );
    CREATE TABLE IF NOT EXISTS bosses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS shareholders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        boss_id INTEGER REFERENCES bosses(id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS teams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        shareholder_id INTEGER REFERENCES shareholders(id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS small_teams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        team_id INTEGER NOT NULL REFERENCES teams(id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS stores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        small_team_id INTEGER REFERENCES small_teams(id),
        team_id INTEGER REFERENCES teams(id),
        shareholder_id INTEGER REFERENCES shareholders(id),
        boss_id INTEGER REFERENCES bosses(id),
        address TEXT,
        status INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        nickname TEXT NOT NULL,
        role_level INTEGER NOT NULL REFERENCES roles(level),
        store_id INTEGER REFERENCES stores(id),
        small_team_id INTEGER REFERENCES small_teams(id),
        team_id INTEGER REFERENCES teams(id),
        shareholder_id INTEGER REFERENCES shareholders(id),
        boss_id INTEGER REFERENCES bosses(id),
        communication_style TEXT DEFAULT '亲切自然',
        status INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS daily_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        store_id INTEGER NOT NULL REFERENCES stores(id),
        report_date TEXT NOT NULL,
        new_visitor_count INTEGER DEFAULT 0,
        new_deal_amount REAL DEFAULT 0,
        new_upgrade_amount REAL DEFAULT 0,
        invite_count INTEGER DEFAULT 0,
        old_consume_count INTEGER DEFAULT 0,
        old_renew_count INTEGER DEFAULT 0,
        old_renew_amount REAL DEFAULT 0,
        outreach_count INTEGER DEFAULT 0,
        new_wechat_count INTEGER DEFAULT 0,
        video_publish_count INTEGER DEFAULT 0,
        douyin_review_count INTEGER DEFAULT 0,
        meituan_review_count INTEGER DEFAULT 0,
        note TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, report_date)
    );
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store_id INTEGER NOT NULL REFERENCES stores(id),
        customer_type TEXT NOT NULL,
        name TEXT NOT NULL,
        gender TEXT,
        age INTEGER,
        phone_mask TEXT,
        region TEXT,
        tags TEXT DEFAULT '[]',
        extra_info TEXT DEFAULT '{}',
        follow_up_cycle TEXT DEFAULT '7天',
        remind_days INTEGER DEFAULT 1,
        next_follow_up_date TEXT,
        last_follow_up_date TEXT,
        status TEXT DEFAULT '跟进中',
        created_by INTEGER NOT NULL REFERENCES users(id),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS follow_up_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL REFERENCES customers(id),
        staff_id INTEGER NOT NULL REFERENCES users(id),
        scheduled_date TEXT NOT NULL,
        remind_days INTEGER DEFAULT 1,
        ai_script TEXT,
        result TEXT,
        is_completed INTEGER DEFAULT 0,
        completed_at TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        uploader_id INTEGER NOT NULL REFERENCES users(id),
        store_id INTEGER NOT NULL REFERENCES stores(id),
        customer_name TEXT,
        result_type TEXT NOT NULL,
        amount REAL DEFAULT 0,
        content_type TEXT DEFAULT '文字',
        content TEXT,
        ai_analysis TEXT,
        visibility TEXT DEFAULT '团队可见',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        type TEXT NOT NULL,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        is_read INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS ai_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store_id INTEGER NOT NULL REFERENCES stores(id),
        report_type TEXT DEFAULT '门店诊断',
        grade TEXT NOT NULL,
        summary TEXT NOT NULL,
        details TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS operational_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store_id INTEGER NOT NULL REFERENCES stores(id),
        title TEXT NOT NULL,
        problem TEXT NOT NULL,
        steps TEXT NOT NULL,
        expected_outcome TEXT NOT NULL,
        status TEXT DEFAULT '待确认',
        feedback_count INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS system_config (
        config_key TEXT PRIMARY KEY,
        config_value TEXT NOT NULL,
        description TEXT
    );
    """
    with db() as connection:
        connection.executescript(schema)
        migrate_organization_schema(connection)
        count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count == 0:
            seed_database(connection)
        else:
            seed_missing_organization_data(connection)


def ensure_column(
    connection: sqlite3.Connection,
    table: str,
    column: str,
    definition: str,
) -> None:
    columns = {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
    }
    if column not in columns:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def migrate_organization_schema(connection: sqlite3.Connection) -> None:
    """Upgrade an existing 1.0 database without discarding user data."""
    ensure_column(connection, "shareholders", "boss_id", "INTEGER REFERENCES bosses(id)")
    ensure_column(connection, "stores", "small_team_id", "INTEGER REFERENCES small_teams(id)")
    ensure_column(connection, "stores", "boss_id", "INTEGER REFERENCES bosses(id)")
    ensure_column(connection, "users", "small_team_id", "INTEGER REFERENCES small_teams(id)")
    ensure_column(connection, "users", "boss_id", "INTEGER REFERENCES bosses(id)")


def seed_missing_organization_data(connection: sqlite3.Connection) -> None:
    if connection.execute("SELECT COUNT(*) FROM bosses").fetchone()[0] == 0:
        connection.execute("INSERT INTO bosses (name) VALUES ('华东运营中心')")
    if connection.execute("SELECT COUNT(*) FROM small_teams").fetchone()[0] == 0:
        connection.execute(
            "INSERT INTO small_teams (name, team_id) VALUES ('杭州核心小组', 1)"
        )
    connection.execute(
        "UPDATE shareholders SET boss_id = COALESCE(boss_id, 1)"
    )
    connection.execute(
        """
        UPDATE stores
        SET small_team_id = COALESCE(small_team_id, 1),
            boss_id = COALESCE(boss_id, 1)
        """
    )
    connection.execute(
        """
        UPDATE users
        SET small_team_id = COALESCE(small_team_id, 1),
            boss_id = COALESCE(boss_id, 1)
        """
    )
    if not connection.execute(
        "SELECT 1 FROM users WHERE username = 'smallleader'"
    ).fetchone():
        connection.execute(
            """
            INSERT INTO users
            (username, password_hash, nickname, role_level, store_id, small_team_id,
             team_id, shareholder_id, boss_id, communication_style)
            VALUES ('smallleader', ?, '吴小组长', 3, 1, 1, 1, 1, 1, '细致亲和')
            """,
            (hash_password("123456"),),
        )
    missing_leaders = [
        ("shareholder", "沈股东", 5, "稳健专业"),
        ("boss", "宫延楼老大", 6, "战略简洁"),
    ]
    for username, nickname, role_level, style in missing_leaders:
        if connection.execute(
            "SELECT 1 FROM users WHERE username = ?", (username,)
        ).fetchone():
            continue
        connection.execute(
            """
            INSERT INTO users
            (username, password_hash, nickname, role_level, store_id, small_team_id,
             team_id, shareholder_id, boss_id, communication_style)
            VALUES (?, ?, ?, ?, 1, 1, 1, 1, 1, ?)
            """,
            (
                username,
                hash_password("123456"),
                nickname,
                role_level,
                style,
            ),
        )


def seed_database(connection: sqlite3.Connection) -> None:
    for level, name in ROLE_NAMES.items():
        connection.execute(
            "INSERT INTO roles (id, name, level) VALUES (?, ?, ?)",
            (level, name, level),
        )
    connection.execute("INSERT INTO bosses (name) VALUES ('华东运营中心')")
    connection.execute(
        "INSERT INTO shareholders (name, boss_id) VALUES ('华东事业股东组', 1)"
    )
    connection.execute("INSERT INTO teams (name, shareholder_id) VALUES ('杭州一部', 1)")
    connection.execute(
        "INSERT INTO small_teams (name, team_id) VALUES ('杭州核心小组', 1)"
    )
    stores = [
        ("西湖旗舰店", 1, 1, "杭州市西湖区文三路 88 号"),
        ("滨江体验店", 1, 1, "杭州市滨江区江南大道 168 号"),
        ("城西社区店", 1, 1, "杭州市余杭区五常大道 36 号"),
    ]
    connection.executemany(
        """
        INSERT INTO stores
        (name, small_team_id, team_id, shareholder_id, boss_id, address)
        VALUES (?, 1, ?, ?, 1, ?)
        """,
        stores,
    )
    users = [
        ("emp001", "张晓兰", 1, 1, 1, 1, "亲切自然"),
        ("emp002", "王欣怡", 1, 1, 1, 1, "专业耐心"),
        ("emp003", "陈雨菲", 1, 1, 1, 1, "朋友式沟通"),
        ("manager", "李店长", 2, 1, 1, 1, "专业可信"),
        ("smallleader", "吴小组长", 3, 1, 1, 1, "细致亲和"),
        ("leader", "周团队长", 4, 1, 1, 1, "简洁有力"),
        ("shareholder", "沈股东", 5, 1, 1, 1, "稳健专业"),
        ("boss", "宫延楼老大", 6, 1, 1, 1, "战略简洁"),
        ("admin", "系统管理员", 7, 1, 1, 1, "专业"),
    ]
    for username, nickname, role, store_id, team_id, shareholder_id, style in users:
        connection.execute(
            """
            INSERT INTO users
            (username, password_hash, nickname, role_level, store_id, small_team_id,
             team_id, shareholder_id, boss_id, communication_style)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?, 1, ?)
            """,
            (
                username,
                hash_password("123456"),
                nickname,
                role,
                store_id,
                team_id,
                shareholder_id,
                style,
            ),
        )

    today = date.today()
    for day_offset in range(14):
        report_day = today - timedelta(days=day_offset)
        for user_id in (1, 2, 3, 4):
            if day_offset == 0 and user_id in (2, 3):
                continue
            base = 2 + ((day_offset + user_id) % 5)
            connection.execute(
                """
                INSERT INTO daily_reports
                (user_id, store_id, report_date, new_visitor_count, new_deal_amount,
                 new_upgrade_amount, invite_count, old_consume_count, old_renew_count,
                 old_renew_amount, outreach_count, new_wechat_count, video_publish_count,
                 douyin_review_count, meituan_review_count, note)
                VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    report_day.isoformat(),
                    base,
                    base * 680 + user_id * 120,
                    base * 160,
                    base + 2,
                    base + 1,
                    base // 2,
                    base * 420,
                    base * 8,
                    base + 3,
                    day_offset % 2,
                    day_offset % 3,
                    (day_offset + 1) % 3,
                    "重点跟进复购客户" if day_offset % 3 == 0 else "",
                ),
            )

    customers = [
        ("成人", "赵女士", "女", 42, "138****6612", "杭州·西湖", ["高价值", "肩颈调理"], "3天", 1, 2, "重点客户"),
        ("小儿", "小宇", "男", 8, "136****2308", "杭州·滨江", ["脾胃虚弱", "复诊"], "7天", 2, 1, "跟进中"),
        ("成人", "陈先生", "男", 51, "159****8821", "杭州·余杭", ["睡眠", "新客"], "5天", 1, 3, "待回访"),
        ("成人", "刘女士", "女", 36, "188****0935", "杭州·西湖", ["亚健康", "已成交"], "14天", 3, 1, "已成交"),
    ]
    for idx, item in enumerate(customers):
        customer_type, name, gender, age, phone, region, tags, cycle, remind, creator, customer_status = item
        next_date = (today + timedelta(days=idx + 1)).isoformat()
        last_date = (today - timedelta(days=idx * 3 + 1)).isoformat()
        connection.execute(
            """
            INSERT INTO customers
            (store_id, customer_type, name, gender, age, phone_mask, region, tags,
             extra_info, follow_up_cycle, remind_days, next_follow_up_date,
             last_follow_up_date, status, created_by)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                customer_type,
                name,
                gender,
                age,
                phone,
                region,
                json.dumps(tags, ensure_ascii=False),
                json.dumps({"健康诉求": tags[-1], "消费决策": "本人"}, ensure_ascii=False),
                cycle,
                remind,
                next_date,
                last_date,
                customer_status,
                creator,
            ),
        )
        connection.execute(
            """
            INSERT INTO follow_up_logs
            (customer_id, staff_id, scheduled_date, remind_days, ai_script)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                idx + 1,
                creator,
                next_date,
                remind,
                f"{name}您好，最近的状态怎么样？我根据您的情况整理了一个简短的调理建议，方便时和您说说。",
            ),
        )

    cases = [
        ("从顾虑到续卡：肩颈客户沟通复盘", 1, "赵女士", "已成交", 6800, "文字", "围绕近期改善感受确认价值，再自然提出续卡建议。", "成功点：先复盘效果，再给阶段目标；可复用话术清晰。"),
        ("价格敏感客户首次沟通", 2, "陈先生", "未成交", 0, "文字", "客户认可体验，但对套餐价格仍有顾虑。", "改进建议：先拆分单次成本，补充阶段性方案，约定二次跟进节点。"),
        ("小儿脾胃调理家长沟通", 3, "小宇家长", "已成交", 2980, "录音转写", "从饮食和睡眠变化切入，说明周期管理的重要性。", "成功点：关注家长感受，专业解释简洁，没有过度承诺。"),
    ]
    for title, uploader, customer, result, amount, content_type, content, analysis in cases:
        connection.execute(
            """
            INSERT INTO cases
            (title, uploader_id, store_id, customer_name, result_type, amount,
             content_type, content, ai_analysis, visibility)
            VALUES (?, ?, 1, ?, ?, ?, ?, ?, ?, '团队可见')
            """,
            (title, uploader, customer, result, amount, content_type, content, analysis),
        )

    notifications = [
        (1, "follow_up", "今日跟进提醒", "赵女士将于明日进入跟进节点，AI 话术已生成。", 0),
        (1, "report", "日报提交成功", "7月经营日报已记录，可在个人仪表盘查看。", 1),
        (1, "case", "案例分析已完成", "你上传的案例已完成分析，点击查看复盘建议。", 0),
        (4, "missing", "日报未填报提醒", "当前门店还有 2 名员工未提交今日日报。", 0),
    ]
    connection.executemany(
        "INSERT INTO notifications (user_id, type, title, content, is_read) VALUES (?, ?, ?, ?, ?)",
        notifications,
    )

    diagnosis_details = {
        "strengths": ["新客成交率高于团队中位数 8%", "老客复购保持稳定"],
        "risks": ["新增微信转化偏低", "本周地推触达下降 12%"],
        "actions": ["每日设定 20 人有效触达目标", "店长复盘新客首访话术", "对 7 天沉默客户分层邀约"],
    }
    connection.execute(
        """
        INSERT INTO ai_reports (store_id, grade, summary, details)
        VALUES (1, '良好', '成交端表现稳定，当前最需要改善的是拓客转化与沉默客户唤醒。', ?)
        """,
        (json.dumps(diagnosis_details, ensure_ascii=False),),
    )
    plan_steps = [
        "早会确认今日触达名单和责任人",
        "午间检查新增微信与邀约进度",
        "闭店前复盘异议客户并生成次日话术",
    ]
    connection.execute(
        """
        INSERT INTO operational_plans
        (store_id, title, problem, steps, expected_outcome, status)
        VALUES (1, '7天新增客户转化提升计划', '新增微信转化率低于团队中位数',
                ?, '7天内新增微信转化率提升 10%，沉默客户唤醒不少于 8 人', '执行中')
        """,
        (json.dumps(plan_steps, ensure_ascii=False),),
    )
    configs = [
        ("daily_reminder_time", "08:00", "日报未填报提醒时间"),
        ("follow_up_push_time", "22:00", "跟进话术推送时间"),
        ("silent_customer_days", "14", "沉默客户判断天数"),
        ("ai_mode", "mock", "AI 服务模式"),
    ]
    connection.executemany(
        "INSERT INTO system_config (config_key, config_value, description) VALUES (?, ?, ?)",
        configs,
    )


class LoginPayload(BaseModel):
    username: str
    password: str


class DailyReportPayload(BaseModel):
    report_date: date = Field(default_factory=date.today)
    new_visitor_count: int = 0
    new_deal_amount: float = 0
    new_upgrade_amount: float = 0
    invite_count: int = 0
    old_consume_count: int = 0
    old_renew_count: int = 0
    old_renew_amount: float = 0
    outreach_count: int = 0
    new_wechat_count: int = 0
    video_publish_count: int = 0
    douyin_review_count: int = 0
    meituan_review_count: int = 0
    note: str = ""


class CustomerPayload(BaseModel):
    customer_type: str = "成人"
    name: str
    gender: str | None = None
    age: int | None = None
    phone: str | None = None
    region: str | None = None
    tags: list[str] = []
    follow_up_cycle: str = "7天"
    remind_days: int = 1
    next_follow_up_date: date | None = None
    extra_info: dict[str, Any] = {}


class FollowUpPayload(BaseModel):
    scheduled_date: date
    remind_days: int = Field(default=1, ge=1, le=3)
    result: str | None = None
    completed: bool = False


class CasePayload(BaseModel):
    title: str
    customer_name: str | None = None
    result_type: str
    amount: float = 0
    content_type: str = "文字"
    content: str
    visibility: str = "团队可见"


class PlanFeedbackPayload(BaseModel):
    status: str
    comment: str | None = None


class UserPayload(BaseModel):
    username: str
    nickname: str
    password: str = "123456"
    role_level: int = Field(ge=1, le=7)
    store_id: int | None = None
    team_id: int | None = None
    status: int = 1


class UserPatchPayload(BaseModel):
    nickname: str | None = None
    role_level: int | None = Field(default=None, ge=1, le=7)
    store_id: int | None = None
    status: int | None = None


class NamePayload(BaseModel):
    name: str = Field(min_length=2, max_length=128)


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="请先登录")
    payload = decode_token(authorization[7:])
    with db() as connection:
        user = row_dict(
            connection.execute(
                """
                SELECT u.*, r.name AS role_name, s.name AS store_name,
                       st.name AS small_team_name, t.name AS team_name,
                       sh.name AS shareholder_name, b.name AS boss_name
                FROM users u
                JOIN roles r ON r.level = u.role_level
                LEFT JOIN stores s ON s.id = u.store_id
                LEFT JOIN small_teams st ON st.id = u.small_team_id
                LEFT JOIN teams t ON t.id = u.team_id
                LEFT JOIN shareholders sh ON sh.id = u.shareholder_id
                LEFT JOIN bosses b ON b.id = u.boss_id
                WHERE u.id = ? AND u.status = 1
                """,
                (payload["uid"],),
            ).fetchone()
        )
    if not user:
        raise HTTPException(status_code=401, detail="账号不存在或已停用")
    user.pop("password_hash", None)
    return user


def require_level(level: int):
    def dependency(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user["role_level"] < level:
            raise HTTPException(status_code=403, detail="当前账号无权执行此操作")
        return user

    return dependency


def scope_clause(user: dict[str, Any], alias: str = "") -> tuple[str, list[Any]]:
    prefix = f"{alias}." if alias else ""
    if user["role_level"] >= 7:
        return "1=1", []
    if user["role_level"] == 6:
        return (
            f"{prefix}store_id IN (SELECT id FROM stores WHERE boss_id = ?)",
            [user["boss_id"]],
        )
    if user["role_level"] == 5:
        return (
            f"{prefix}store_id IN (SELECT id FROM stores WHERE shareholder_id = ?)",
            [user["shareholder_id"]],
        )
    if user["role_level"] == 4:
        return (
            f"{prefix}store_id IN (SELECT id FROM stores WHERE team_id = ?)",
            [user["team_id"]],
        )
    if user["role_level"] == 3:
        return (
            f"{prefix}store_id IN (SELECT id FROM stores WHERE small_team_id = ?)",
            [user["small_team_id"]],
        )
    if user["role_level"] >= 2:
        return f"{prefix}store_id = ?", [user["store_id"]]
    if alias == "dr":
        return f"{prefix}user_id = ?", [user["id"]]
    return f"{prefix}store_id = ?", [user["store_id"]]


SCOPE_DEFINITIONS = {
    "store": {"label": "门店", "required_level": 2, "table": "stores"},
    "small_team": {"label": "小团队长", "required_level": 3, "table": "small_teams"},
    "team": {"label": "团队长", "required_level": 4, "table": "teams"},
    "shareholder": {"label": "股东", "required_level": 5, "table": "shareholders"},
    "boss": {"label": "老大", "required_level": 6, "table": "bosses"},
}


def placeholders(values: list[int]) -> str:
    return ", ".join("?" for _ in values) or "NULL"


def accessible_store_ids(
    connection: sqlite3.Connection,
    user: dict[str, Any],
) -> list[int]:
    if user["role_level"] >= 7:
        rows = connection.execute("SELECT id FROM stores WHERE status = 1").fetchall()
    elif user["role_level"] >= 6:
        rows = connection.execute(
            "SELECT id FROM stores WHERE status = 1 AND boss_id = ?",
            (user["boss_id"],),
        ).fetchall()
    elif user["role_level"] >= 5:
        rows = connection.execute(
            "SELECT id FROM stores WHERE status = 1 AND shareholder_id = ?",
            (user["shareholder_id"],),
        ).fetchall()
    elif user["role_level"] >= 4:
        rows = connection.execute(
            "SELECT id FROM stores WHERE status = 1 AND team_id = ?",
            (user["team_id"],),
        ).fetchall()
    elif user["role_level"] >= 3:
        rows = connection.execute(
            "SELECT id FROM stores WHERE status = 1 AND small_team_id = ?",
            (user["small_team_id"],),
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT id FROM stores WHERE id = ? AND status = 1",
            (user["store_id"],),
        ).fetchall()
    return [row["id"] for row in rows]


def scope_store_ids(
    connection: sqlite3.Connection,
    scope_type: str,
    scope_id: int,
) -> list[int]:
    column_map = {
        "store": "id",
        "small_team": "small_team_id",
        "team": "team_id",
        "shareholder": "shareholder_id",
        "boss": "boss_id",
    }
    column = column_map[scope_type]
    rows = connection.execute(
        f"SELECT id FROM stores WHERE status = 1 AND {column} = ?",
        (scope_id,),
    ).fetchall()
    return [row["id"] for row in rows]


def default_dashboard_scope(
    connection: sqlite3.Connection,
    user: dict[str, Any],
) -> tuple[str, int]:
    if user["role_level"] <= 1:
        return "personal", user["id"]
    if user["role_level"] == 2:
        return "store", user["store_id"]
    if user["role_level"] == 3:
        return "small_team", user["small_team_id"]
    if user["role_level"] == 4:
        return "team", user["team_id"]
    if user["role_level"] == 5:
        return "shareholder", user["shareholder_id"]
    if user["role_level"] == 6:
        return "boss", user["boss_id"]
    first_boss = connection.execute(
        "SELECT id FROM bosses ORDER BY id LIMIT 1"
    ).fetchone()
    return "boss", first_boss["id"] if first_boss else 1


def resolve_dashboard_scope(
    connection: sqlite3.Connection,
    user: dict[str, Any],
    requested_type: str | None,
    requested_id: int | None,
) -> dict[str, Any]:
    if user["role_level"] == 1:
        return {
            "type": "personal",
            "id": user["id"],
            "label": "个人",
            "name": user["nickname"],
            "store_ids": [user["store_id"]],
        }

    scope_type, scope_id = (
        (requested_type, requested_id)
        if requested_type and requested_id
        else default_dashboard_scope(connection, user)
    )
    if scope_type not in SCOPE_DEFINITIONS:
        raise HTTPException(status_code=422, detail="无效的数据范围")
    definition = SCOPE_DEFINITIONS[scope_type]
    if user["role_level"] < definition["required_level"]:
        raise HTTPException(status_code=403, detail="当前角色无权查看该层级")

    row = connection.execute(
        f"SELECT id, name FROM {definition['table']} WHERE id = ?",
        (scope_id,),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="所选组织不存在")

    selected_store_ids = scope_store_ids(connection, scope_type, scope_id)
    allowed_store_ids = set(accessible_store_ids(connection, user))
    if user["role_level"] < 7 and not set(selected_store_ids).issubset(
        allowed_store_ids
    ):
        raise HTTPException(status_code=403, detail="所选组织超出当前账号的数据范围")
    return {
        "type": scope_type,
        "id": scope_id,
        "label": definition["label"],
        "name": row["name"],
        "store_ids": selected_store_ids,
    }


def dashboard_scope_options(
    connection: sqlite3.Connection,
    user: dict[str, Any],
) -> dict[str, Any]:
    if user["role_level"] == 1:
        return {
            "levels": [],
            "default": {
                "type": "personal",
                "id": user["id"],
                "label": "个人",
                "name": user["nickname"],
            },
        }
    allowed_store_ids = accessible_store_ids(connection, user)
    store_list = placeholders(allowed_store_ids)
    queries = {
        "store": (
            f"SELECT id, name FROM stores WHERE id IN ({store_list}) ORDER BY id",
            allowed_store_ids,
        ),
        "small_team": (
            f"""
            SELECT DISTINCT st.id, st.name
            FROM small_teams st JOIN stores s ON s.small_team_id = st.id
            WHERE s.id IN ({store_list}) ORDER BY st.id
            """,
            allowed_store_ids,
        ),
        "team": (
            f"""
            SELECT DISTINCT t.id, t.name
            FROM teams t JOIN stores s ON s.team_id = t.id
            WHERE s.id IN ({store_list}) ORDER BY t.id
            """,
            allowed_store_ids,
        ),
        "shareholder": (
            f"""
            SELECT DISTINCT sh.id, sh.name
            FROM shareholders sh JOIN stores s ON s.shareholder_id = sh.id
            WHERE s.id IN ({store_list}) ORDER BY sh.id
            """,
            allowed_store_ids,
        ),
        "boss": (
            f"""
            SELECT DISTINCT b.id, b.name
            FROM bosses b JOIN stores s ON s.boss_id = b.id
            WHERE s.id IN ({store_list}) ORDER BY b.id
            """,
            allowed_store_ids,
        ),
    }
    levels = []
    for scope_type, definition in SCOPE_DEFINITIONS.items():
        if user["role_level"] < definition["required_level"]:
            continue
        query, params = queries[scope_type]
        options = [
            dict(row) for row in connection.execute(query, params).fetchall()
        ]
        levels.append(
            {
                "type": scope_type,
                "label": definition["label"],
                "options": options,
            }
        )
    default_type, default_id = default_dashboard_scope(connection, user)
    default_scope = resolve_dashboard_scope(
        connection, user, default_type, default_id
    )
    default_scope.pop("store_ids", None)
    return {"levels": levels, "default": default_scope}


def serialize_json_fields(item: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    for field in fields:
        if field in item and isinstance(item[field], str):
            try:
                item[field] = json.loads(item[field])
            except json.JSONDecodeError:
                pass
    return item


def mask_phone(phone: str | None) -> str | None:
    if not phone:
        return phone
    digits = "".join(char for char in phone if char.isdigit())
    if len(digits) >= 7:
        return f"{digits[:3]}****{digits[-4:]}"
    return phone


app = FastAPI(
    title="宫延楼门店超级 AI 系统 API",
    version="1.0.0",
    description="门店数字化运营、客户跟进和 AI 辅助分析接口",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_database()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": "1.0.0"}


@app.post("/api/auth/login")
def login(payload: LoginPayload) -> dict[str, Any]:
    with db() as connection:
        user = row_dict(
            connection.execute(
                """
                SELECT u.*, r.name AS role_name, s.name AS store_name,
                       st.name AS small_team_name, t.name AS team_name,
                       sh.name AS shareholder_name, b.name AS boss_name
                FROM users u
                JOIN roles r ON r.level = u.role_level
                LEFT JOIN stores s ON s.id = u.store_id
                LEFT JOIN small_teams st ON st.id = u.small_team_id
                LEFT JOIN teams t ON t.id = u.team_id
                LEFT JOIN shareholders sh ON sh.id = u.shareholder_id
                LEFT JOIN bosses b ON b.id = u.boss_id
                WHERE u.username = ?
                """,
                (payload.username,),
            ).fetchone()
        )
    if not user or user["password_hash"] != hash_password(payload.password):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if user["status"] != 1:
        raise HTTPException(status_code=403, detail="账号已停用")
    user.pop("password_hash", None)
    return {"token": encode_token(user["id"]), "user": user}


@app.get("/api/auth/me")
def current_user(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return user


@app.get("/api/dashboard/scopes")
def get_dashboard_scopes(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    with db() as connection:
        return dashboard_scope_options(connection, user)


@app.get("/api/dashboard/overview")
def dashboard_overview(
    period: str = Query(default="week", pattern="^(day|week|month)$"),
    scope_type: str | None = Query(default=None),
    scope_id: int | None = Query(default=None, ge=1),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    days = {"day": 1, "week": 7, "month": 30}[period]
    start_date = (date.today() - timedelta(days=days - 1)).isoformat()
    with db() as connection:
        selected_scope = resolve_dashboard_scope(
            connection, user, scope_type, scope_id
        )
        selected_store_ids = selected_scope["store_ids"]
        if selected_scope["type"] == "personal":
            clause = "dr.user_id = ?"
            params = [user["id"]]
            customer_clause = "c.created_by = ?"
            customer_params = [user["id"]]
        else:
            store_list = placeholders(selected_store_ids)
            clause = f"dr.store_id IN ({store_list})"
            params = selected_store_ids
            customer_clause = f"c.store_id IN ({store_list})"
            customer_params = selected_store_ids
        metrics = row_dict(
            connection.execute(
                f"""
                SELECT
                    COALESCE(SUM(new_visitor_count), 0) AS new_visitors,
                    COALESCE(SUM(new_deal_amount + new_upgrade_amount + old_renew_amount), 0) AS revenue,
                    COALESCE(SUM(invite_count), 0) AS invites,
                    COALESCE(SUM(new_wechat_count), 0) AS new_wechat,
                    COALESCE(SUM(old_renew_count), 0) AS renewals,
                    COUNT(DISTINCT report_date || '-' || user_id) AS report_count
                FROM daily_reports dr
                WHERE dr.report_date >= ? AND {clause}
                """,
                [start_date, *params],
            ).fetchone()
        )
        trend_rows = connection.execute(
            f"""
            SELECT report_date,
                   SUM(new_deal_amount + new_upgrade_amount + old_renew_amount) AS revenue,
                   SUM(new_visitor_count) AS visitors
            FROM daily_reports dr
            WHERE dr.report_date >= ? AND {clause}
            GROUP BY report_date ORDER BY report_date
            """,
            [start_date, *params],
        ).fetchall()
        customer_summary = row_dict(
            connection.execute(
                f"""
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN c.status = '重点客户' THEN 1 ELSE 0 END) AS priority,
                       SUM(CASE WHEN date(c.next_follow_up_date) <= date('now', '+2 day') THEN 1 ELSE 0 END) AS due
                FROM customers c WHERE {customer_clause}
                """,
                customer_params,
            ).fetchone()
        )
        diagnosis = row_dict(
            connection.execute(
                "SELECT * FROM ai_reports WHERE store_id = ? ORDER BY id DESC LIMIT 1",
                (
                    selected_store_ids[0]
                    if selected_store_ids
                    else user["store_id"] or 1,
                ),
            ).fetchone()
        )
        top_staff = [
            dict(row)
            for row in connection.execute(
                f"""
                SELECT u.nickname,
                       SUM(dr.new_deal_amount + dr.new_upgrade_amount + dr.old_renew_amount) AS revenue
                FROM daily_reports dr JOIN users u ON u.id = dr.user_id
                WHERE dr.report_date >= ? AND {clause}
                GROUP BY u.id ORDER BY revenue DESC LIMIT 4
                """,
                [start_date, *params],
            ).fetchall()
        ]
    if diagnosis:
        serialize_json_fields(diagnosis, ("details",))
    selected_scope.pop("store_ids", None)
    return {
        "period": period,
        "scope": selected_scope,
        "metrics": metrics,
        "trend": [dict(row) for row in trend_rows],
        "customers": customer_summary,
        "diagnosis": diagnosis,
        "top_staff": top_staff,
    }


@app.get("/api/daily-reports")
def list_daily_reports(
    limit: int = Query(default=30, ge=1, le=100),
    user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    clause, params = scope_clause(user, "dr")
    with db() as connection:
        rows = connection.execute(
            f"""
            SELECT dr.*, u.nickname, s.name AS store_name
            FROM daily_reports dr
            JOIN users u ON u.id = dr.user_id
            JOIN stores s ON s.id = dr.store_id
            WHERE {clause}
            ORDER BY dr.report_date DESC, dr.id DESC LIMIT ?
            """,
            [*params, limit],
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/daily-reports", status_code=status.HTTP_201_CREATED)
def submit_daily_report(
    payload: DailyReportPayload,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    values = [getattr(payload, field) for field in REPORT_FIELDS]
    with db() as connection:
        connection.execute(
            f"""
            INSERT INTO daily_reports
            (user_id, store_id, report_date, {", ".join(REPORT_FIELDS)}, note)
            VALUES (?, ?, ?, {", ".join("?" for _ in REPORT_FIELDS)}, ?)
            ON CONFLICT(user_id, report_date) DO UPDATE SET
                {", ".join(f"{field}=excluded.{field}" for field in REPORT_FIELDS)},
                note=excluded.note, updated_at=CURRENT_TIMESTAMP
            """,
            [user["id"], user["store_id"], payload.report_date.isoformat(), *values, payload.note],
        )
        report = row_dict(
            connection.execute(
                "SELECT * FROM daily_reports WHERE user_id = ? AND report_date = ?",
                (user["id"], payload.report_date.isoformat()),
            ).fetchone()
        )
    return report or {}


@app.get("/api/daily-reports/missing")
def missing_daily_reports(
    report_date: date = Query(default_factory=date.today),
    user: dict[str, Any] = Depends(require_level(2)),
) -> list[dict[str, Any]]:
    with db() as connection:
        rows = connection.execute(
            """
            SELECT u.id, u.nickname, u.username, s.name AS store_name
            FROM users u LEFT JOIN stores s ON s.id = u.store_id
            WHERE u.status = 1 AND u.role_level = 1 AND u.store_id = ?
              AND NOT EXISTS (
                SELECT 1 FROM daily_reports dr
                WHERE dr.user_id = u.id AND dr.report_date = ?
              )
            ORDER BY u.nickname
            """,
            (user["store_id"], report_date.isoformat()),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/customers")
def list_customers(
    search: str = "",
    customer_status: str = "",
    user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    clause, params = scope_clause(user, "c")
    filters = [clause]
    if search:
        filters.append("(c.name LIKE ? OR c.phone_mask LIKE ? OR c.tags LIKE ?)")
        params.extend([f"%{search}%"] * 3)
    if customer_status:
        filters.append("c.status = ?")
        params.append(customer_status)
    with db() as connection:
        rows = connection.execute(
            f"""
            SELECT c.*, u.nickname AS owner_name, s.name AS store_name
            FROM customers c
            JOIN users u ON u.id = c.created_by
            JOIN stores s ON s.id = c.store_id
            WHERE {" AND ".join(filters)}
            ORDER BY
              CASE c.status WHEN '重点客户' THEN 0 WHEN '待回访' THEN 1 ELSE 2 END,
              c.next_follow_up_date
            """,
            params,
        ).fetchall()
    return [
        serialize_json_fields(dict(row), ("tags", "extra_info"))
        for row in rows
    ]


@app.post("/api/customers", status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerPayload,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    next_date = payload.next_follow_up_date or date.today() + timedelta(days=7)
    with db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO customers
            (store_id, customer_type, name, gender, age, phone_mask, region, tags,
             extra_info, follow_up_cycle, remind_days, next_follow_up_date,
             status, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '跟进中', ?)
            """,
            (
                user["store_id"],
                payload.customer_type,
                payload.name,
                payload.gender,
                payload.age,
                mask_phone(payload.phone),
                payload.region,
                json.dumps(payload.tags, ensure_ascii=False),
                json.dumps(payload.extra_info, ensure_ascii=False),
                payload.follow_up_cycle,
                payload.remind_days,
                next_date.isoformat(),
                user["id"],
            ),
        )
        customer_id = cursor.lastrowid
        connection.execute(
            """
            INSERT INTO follow_up_logs
            (customer_id, staff_id, scheduled_date, remind_days, ai_script)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                customer_id,
                user["id"],
                next_date.isoformat(),
                payload.remind_days,
                generate_script(payload.name, payload.tags, user["communication_style"]),
            ),
        )
        item = row_dict(connection.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone())
    return serialize_json_fields(item or {}, ("tags", "extra_info"))


@app.get("/api/customers/{customer_id}")
def customer_detail(
    customer_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    clause, params = scope_clause(user, "c")
    with db() as connection:
        item = row_dict(
            connection.execute(
                f"""
                SELECT c.*, u.nickname AS owner_name, s.name AS store_name
                FROM customers c JOIN users u ON u.id = c.created_by
                JOIN stores s ON s.id = c.store_id
                WHERE c.id = ? AND {clause}
                """,
                [customer_id, *params],
            ).fetchone()
        )
        logs = [
            dict(row)
            for row in connection.execute(
                "SELECT * FROM follow_up_logs WHERE customer_id = ? ORDER BY scheduled_date DESC",
                (customer_id,),
            ).fetchall()
        ]
    if not item:
        raise HTTPException(status_code=404, detail="客户不存在")
    serialize_json_fields(item, ("tags", "extra_info"))
    item["follow_up_logs"] = logs
    return item


def generate_script(name: str, tags: list[str], style: str) -> str:
    focus = "、".join(tags[:2]) if tags else "最近的状态"
    return (
        f"{name}您好，我是宫延楼的健康顾问。想关心一下您最近关于{focus}的感受。"
        f"我按“{style}”的方式为您整理了两点简单建议，您方便时我发给您看看。"
    )


@app.get("/api/customers/{customer_id}/ai-script")
def customer_ai_script(
    customer_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    detail = customer_detail(customer_id, user)
    return {
        "script": generate_script(detail["name"], detail["tags"], user["communication_style"]),
        "mode": os.getenv("GYL_AI_MODE", "mock"),
    }


@app.post("/api/customers/{customer_id}/follow-up")
def record_follow_up(
    customer_id: int,
    payload: FollowUpPayload,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    detail = customer_detail(customer_id, user)
    script = generate_script(detail["name"], detail["tags"], user["communication_style"])
    with db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO follow_up_logs
            (customer_id, staff_id, scheduled_date, remind_days, ai_script, result,
             is_completed, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                customer_id,
                user["id"],
                payload.scheduled_date.isoformat(),
                payload.remind_days,
                script,
                payload.result,
                int(payload.completed),
                datetime.now().isoformat(timespec="seconds") if payload.completed else None,
            ),
        )
        connection.execute(
            """
            UPDATE customers
            SET next_follow_up_date = ?, remind_days = ?,
                last_follow_up_date = CASE WHEN ? THEN date('now') ELSE last_follow_up_date END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (payload.scheduled_date.isoformat(), payload.remind_days, int(payload.completed), customer_id),
        )
    return {"id": cursor.lastrowid, "ai_script": script}


@app.get("/api/cases")
def list_cases(
    result_type: str = "",
    user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    clause, params = scope_clause(user, "c")
    filters = [clause]
    if result_type:
        filters.append("c.result_type = ?")
        params.append(result_type)
    with db() as connection:
        rows = connection.execute(
            f"""
            SELECT c.*, u.nickname AS uploader_name, s.name AS store_name
            FROM cases c JOIN users u ON u.id = c.uploader_id
            JOIN stores s ON s.id = c.store_id
            WHERE {" AND ".join(filters)}
            ORDER BY c.created_at DESC, c.id DESC
            """,
            params,
        ).fetchall()
    return [dict(row) for row in rows]


def analyze_case(payload: CasePayload) -> str:
    if payload.result_type == "已成交":
        return "成交亮点：先确认客户真实感受，再给出清晰的阶段目标。建议将关键问句沉淀为团队模板。"
    return "未成交复盘：客户顾虑尚未被充分量化。建议拆解方案价值、降低首次决策压力，并约定明确的二次跟进时间。"


@app.post("/api/cases", status_code=status.HTTP_201_CREATED)
def create_case(
    payload: CasePayload,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    analysis = analyze_case(payload)
    with db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO cases
            (title, uploader_id, store_id, customer_name, result_type, amount,
             content_type, content, ai_analysis, visibility)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title,
                user["id"],
                user["store_id"],
                payload.customer_name,
                payload.result_type,
                payload.amount,
                payload.content_type,
                payload.content,
                analysis,
                payload.visibility,
            ),
        )
        item = row_dict(connection.execute("SELECT * FROM cases WHERE id = ?", (cursor.lastrowid,)).fetchone())
    return item or {}


@app.get("/api/rankings")
def rankings(
    period: str = Query(default="week", pattern="^(day|week|month)$"),
    metric: str = Query(default="revenue", pattern="^(revenue|visitors|invites|renewals|wechat)$"),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    days = {"day": 1, "week": 7, "month": 30}[period]
    start_date = (date.today() - timedelta(days=days - 1)).isoformat()
    metric_sql = {
        "revenue": "SUM(dr.new_deal_amount + dr.new_upgrade_amount + dr.old_renew_amount)",
        "visitors": "SUM(dr.new_visitor_count)",
        "invites": "SUM(dr.invite_count)",
        "renewals": "SUM(dr.old_renew_count)",
        "wechat": "SUM(dr.new_wechat_count)",
    }[metric]
    clause, params = scope_clause(user, "dr")
    with db() as connection:
        rows = connection.execute(
            f"""
            SELECT u.id, u.nickname, s.name AS store_name, {metric_sql} AS value
            FROM daily_reports dr
            JOIN users u ON u.id = dr.user_id
            JOIN stores s ON s.id = dr.store_id
            WHERE dr.report_date >= ? AND {clause}
            GROUP BY u.id ORDER BY value DESC
            """,
            [start_date, *params],
        ).fetchall()
    items = []
    for index, row in enumerate(rows):
        item = dict(row)
        item["rank"] = index + 1
        item["is_me"] = row["id"] == user["id"]
        items.append(item)
    return {"period": period, "metric": metric, "items": items}


@app.get("/api/ai/diagnosis")
def diagnosis(user: dict[str, Any] = Depends(require_level(2))) -> dict[str, Any]:
    with db() as connection:
        item = row_dict(
            connection.execute(
                "SELECT * FROM ai_reports WHERE store_id = ? ORDER BY id DESC LIMIT 1",
                (user["store_id"],),
            ).fetchone()
        )
    if not item:
        raise HTTPException(status_code=404, detail="暂无诊断报告")
    return serialize_json_fields(item, ("details",))


@app.post("/api/ai/diagnosis")
def regenerate_diagnosis(user: dict[str, Any] = Depends(require_level(2))) -> dict[str, Any]:
    details = {
        "strengths": ["客户复购金额保持稳定", "本周邀约执行率较上周提升"],
        "risks": ["新客留资率仍有提升空间", "部分客户跟进节点集中"],
        "actions": ["按价值分层分配客户", "早会确认今日重点邀约", "闭店前完成话术复盘"],
    }
    with db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO ai_reports (store_id, grade, summary, details)
            VALUES (?, '良好', '门店经营整体稳健，建议下一阶段聚焦留资和高价值客户分层跟进。', ?)
            """,
            (user["store_id"], json.dumps(details, ensure_ascii=False)),
        )
        item = row_dict(connection.execute("SELECT * FROM ai_reports WHERE id = ?", (cursor.lastrowid,)).fetchone())
    return serialize_json_fields(item or {}, ("details",))


@app.get("/api/ai/plans")
def list_plans(user: dict[str, Any] = Depends(require_level(2))) -> list[dict[str, Any]]:
    clause, params = scope_clause(user, "p")
    with db() as connection:
        rows = connection.execute(
            f"SELECT p.*, s.name AS store_name FROM operational_plans p JOIN stores s ON s.id=p.store_id WHERE {clause} ORDER BY p.id DESC",
            params,
        ).fetchall()
    return [serialize_json_fields(dict(row), ("steps",)) for row in rows]


@app.post("/api/ai/plans/{plan_id}/feedback")
def feedback_plan(
    plan_id: int,
    payload: PlanFeedbackPayload,
    user: dict[str, Any] = Depends(require_level(2)),
) -> dict[str, Any]:
    allowed = {"待确认", "已接受", "已拒绝", "执行中", "已完成"}
    if payload.status not in allowed:
        raise HTTPException(status_code=422, detail="无效的方案状态")
    with db() as connection:
        connection.execute(
            """
            UPDATE operational_plans
            SET status = ?, feedback_count = feedback_count + 1
            WHERE id = ? AND store_id = ?
            """,
            (payload.status, plan_id, user["store_id"]),
        )
        item = row_dict(connection.execute("SELECT * FROM operational_plans WHERE id = ?", (plan_id,)).fetchone())
    if not item:
        raise HTTPException(status_code=404, detail="方案不存在")
    return serialize_json_fields(item, ("steps",))


@app.get("/api/notifications")
def list_notifications(user: dict[str, Any] = Depends(get_current_user)) -> list[dict[str, Any]]:
    with db() as connection:
        rows = connection.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (user["id"],),
        ).fetchall()
    return [dict(row) for row in rows]


@app.put("/api/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, bool]:
    with db() as connection:
        connection.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
            (notification_id, user["id"]),
        )
    return {"success": True}


@app.get("/api/admin/users")
def admin_users(user: dict[str, Any] = Depends(require_level(7))) -> list[dict[str, Any]]:
    with db() as connection:
        rows = connection.execute(
            """
            SELECT u.id, u.username, u.nickname, u.role_level, r.name AS role_name,
                   u.status, u.store_id, s.name AS store_name, u.team_id,
                   t.name AS team_name, u.created_at
            FROM users u JOIN roles r ON r.level=u.role_level
            LEFT JOIN stores s ON s.id=u.store_id
            LEFT JOIN teams t ON t.id=u.team_id
            ORDER BY u.role_level DESC, u.id
            """
        ).fetchall()
    return [dict(row) for row in rows]


@app.post("/api/admin/users", status_code=status.HTTP_201_CREATED)
def admin_create_user(
    payload: UserPayload,
    user: dict[str, Any] = Depends(require_level(7)),
) -> dict[str, Any]:
    try:
        with db() as connection:
            organization = row_dict(
                connection.execute(
                    """
                    SELECT small_team_id, team_id, shareholder_id, boss_id
                    FROM stores WHERE id = ?
                    """,
                    (payload.store_id,),
                ).fetchone()
            ) or {}
            cursor = connection.execute(
                """
                INSERT INTO users
                (username, password_hash, nickname, role_level, store_id,
                 small_team_id, team_id, shareholder_id, boss_id, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.username,
                    hash_password(payload.password),
                    payload.nickname,
                    payload.role_level,
                    payload.store_id,
                    organization.get("small_team_id"),
                    organization.get("team_id") or payload.team_id,
                    organization.get("shareholder_id"),
                    organization.get("boss_id"),
                    payload.status,
                ),
            )
            item = row_dict(connection.execute("SELECT id, username, nickname, role_level, status FROM users WHERE id=?", (cursor.lastrowid,)).fetchone())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="该登录账号已存在")
    return item or {}


@app.patch("/api/admin/users/{user_id}")
def admin_patch_user(
    user_id: int,
    payload: UserPatchPayload,
    user: dict[str, Any] = Depends(require_level(7)),
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=422, detail="没有需要更新的字段")
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with db() as connection:
        connection.execute(
            f"UPDATE users SET {assignments} WHERE id = ?",
            [*updates.values(), user_id],
        )
        item = row_dict(
            connection.execute(
                "SELECT id, username, nickname, role_level, store_id, status FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        )
    if not item:
        raise HTTPException(status_code=404, detail="账号不存在")
    return item


@app.get("/api/admin/stores")
def admin_stores(user: dict[str, Any] = Depends(require_level(7))) -> list[dict[str, Any]]:
    with db() as connection:
        rows = connection.execute(
            """
            SELECT s.*, t.name AS team_name, sh.name AS shareholder_name,
                   COUNT(DISTINCT u.id) AS user_count
            FROM stores s
            LEFT JOIN teams t ON t.id=s.team_id
            LEFT JOIN shareholders sh ON sh.id=s.shareholder_id
            LEFT JOIN users u ON u.store_id=s.id
            GROUP BY s.id ORDER BY s.id
            """
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/api/admin/teams")
def admin_teams(user: dict[str, Any] = Depends(require_level(7))) -> list[dict[str, Any]]:
    with db() as connection:
        rows = connection.execute(
            """
            SELECT t.id, t.name, t.shareholder_id, sh.name AS shareholder_name,
                   COUNT(DISTINCT s.id) AS store_count,
                   COUNT(DISTINCT u.id) AS user_count
            FROM teams t
            LEFT JOIN shareholders sh ON sh.id = t.shareholder_id
            LEFT JOIN stores s ON s.team_id = t.id
            LEFT JOIN users u ON u.team_id = t.id
            GROUP BY t.id ORDER BY t.id
            """
        ).fetchall()
    return [dict(row) for row in rows]


@app.patch("/api/admin/teams/{team_id}")
def admin_patch_team(
    team_id: int,
    payload: NamePayload,
    user: dict[str, Any] = Depends(require_level(7)),
) -> dict[str, Any]:
    team_name = payload.name.strip()
    if len(team_name) < 2:
        raise HTTPException(status_code=422, detail="团队名称至少需要 2 个字符")
    with db() as connection:
        connection.execute(
            "UPDATE teams SET name = ? WHERE id = ?",
            (team_name, team_id),
        )
        item = row_dict(
            connection.execute(
                "SELECT id, name, shareholder_id FROM teams WHERE id = ?",
                (team_id,),
            ).fetchone()
        )
    if not item:
        raise HTTPException(status_code=404, detail="团队不存在")
    return item


@app.get("/api/admin/config")
def get_config(user: dict[str, Any] = Depends(require_level(7))) -> list[dict[str, Any]]:
    with db() as connection:
        rows = connection.execute("SELECT * FROM system_config ORDER BY config_key").fetchall()
    return [dict(row) for row in rows]
