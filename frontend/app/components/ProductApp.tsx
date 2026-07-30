"use client";
/* eslint-disable react-hooks/set-state-in-effect */

import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  Bell,
  BookOpenText,
  BriefcaseBusiness,
  Building2,
  CalendarDays,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  CircleAlert,
  ClipboardPenLine,
  Clock3,
  FileText,
  Filter,
  HeartHandshake,
  LayoutDashboard,
  LoaderCircle,
  LogOut,
  Menu,
  MessageSquareText,
  Phone,
  Plus,
  RefreshCw,
  Search,
  Settings,
  Sparkles,
  Store,
  Target,
  Trophy,
  UserPlus,
  UserRound,
  UsersRound,
  WalletCards,
  X,
  Zap,
} from "lucide-react";
import {
  FormEvent,
  ReactNode,
  useCallback,
  useEffect,
  useState,
} from "react";
import { api, getStoredToken, storeToken } from "../lib/api";
import type {
  AdminUser,
  CaseItem,
  Customer,
  DailyReport,
  DashboardData,
  DashboardScopes,
  NotificationItem,
  Plan,
  RankingItem,
  User,
} from "../types";

type PageKey =
  | "overview"
  | "reports"
  | "customers"
  | "cases"
  | "ranking"
  | "ai"
  | "notifications"
  | "admin"
  | "profile";

type Toast = { id: number; message: string; kind: "success" | "error" };

const navItems: Array<{
  key: PageKey;
  label: string;
  icon: typeof LayoutDashboard;
  minRole?: number;
}> = [
  { key: "overview", label: "经营总览", icon: LayoutDashboard },
  { key: "reports", label: "日报填报", icon: ClipboardPenLine },
  { key: "ranking", label: "业绩榜单", icon: Trophy },
  { key: "customers", label: "客户管理", icon: UsersRound },
  { key: "cases", label: "案例共享", icon: BriefcaseBusiness },
  { key: "ai", label: "AI 经营助手", icon: Sparkles, minRole: 2 },
  { key: "notifications", label: "消息中心", icon: Bell },
  { key: "admin", label: "管理后台", icon: Settings, minRole: 7 },
];

const pageTitles: Record<PageKey, { title: string; eyebrow: string }> = {
  overview: { title: "经营总览", eyebrow: "数据驾驶舱" },
  reports: { title: "日报填报", eyebrow: "拓 · 留 · 锁 · 升" },
  customers: { title: "客户管理", eyebrow: "精细化客户运营" },
  cases: { title: "案例共享", eyebrow: "团队经验沉淀" },
  ranking: { title: "业绩榜单", eyebrow: "目标与荣誉" },
  ai: { title: "AI 经营助手", eyebrow: "诊断与行动方案" },
  notifications: { title: "消息中心", eyebrow: "待办与提醒" },
  admin: { title: "管理后台", eyebrow: "组织与系统配置" },
  profile: { title: "个人中心", eyebrow: "账号与偏好" },
};

const formatMoney = (value: number) =>
  new Intl.NumberFormat("zh-CN", {
    style: "currency",
    currency: "CNY",
    maximumFractionDigits: 0,
  }).format(value || 0);

const shortDate = (value: string) => {
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? value
    : `${parsed.getMonth() + 1}月${parsed.getDate()}日`;
};

const todayString = () => new Date().toISOString().slice(0, 10);
const TODAY_TIME = new Date(todayString()).getTime();
const NEXT_WEEK_DATE = new Date(TODAY_TIME + 7 * 86400000).toISOString().slice(0, 10);

export default function ProductApp() {
  const [user, setUser] = useState<User | null>(null);
  const [booting, setBooting] = useState(true);
  const [activePage, setActivePage] = useState<PageKey>("overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = useCallback((message: string, kind: Toast["kind"] = "success") => {
    const id = Date.now();
    setToasts((items) => [...items, { id, message, kind }]);
    window.setTimeout(
      () => setToasts((items) => items.filter((item) => item.id !== id)),
      3200,
    );
  }, []);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setBooting(false);
      return;
    }
    api<User>("/api/auth/me", {}, token)
      .then(setUser)
      .catch(() => storeToken(null))
      .finally(() => setBooting(false));
  }, []);

  const logout = () => {
    storeToken(null);
    setUser(null);
    setActivePage("overview");
  };

  if (booting) return <BootScreen />;
  if (!user) {
    return (
      <LoginScreen
        onLogin={(nextUser) => {
          setUser(nextUser);
          notify(`欢迎回来，${nextUser.nickname}`);
        }}
      />
    );
  }

  const current = pageTitles[activePage];
  const visibleNav = navItems.filter(
    (item) => !item.minRole || user.role_level >= item.minRole,
  );

  return (
    <div className="app-frame">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">
            <HeartHandshake size={22} strokeWidth={2.1} />
          </div>
          <div>
            <strong>宫延楼</strong>
            <span>门店超级AI系统</span>
          </div>
          <button
            className="mobile-close icon-button"
            onClick={() => setSidebarOpen(false)}
            aria-label="关闭菜单"
          >
            <X size={20} />
          </button>
        </div>

        <div className="store-chip">
          <div className="store-chip-icon">
            {user.role_level <= 2 ? <Store size={18} /> : <UsersRound size={18} />}
          </div>
          <div>
            <span>{user.role_level <= 2 ? "当前门店" : "当前团队"}</span>
            <strong>
              {user.role_level <= 2
                ? user.store_name || "暂未绑定门店"
                : user.team_name || "暂未绑定团队"}
            </strong>
          </div>
          <ChevronDown size={15} />
        </div>

        <nav className="side-nav" aria-label="主要导航">
          <span className="nav-section-label">工作台</span>
          {visibleNav.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.key}
                className={activePage === item.key ? "active" : ""}
                onClick={() => {
                  setActivePage(item.key);
                  setSidebarOpen(false);
                }}
              >
                <Icon size={19} strokeWidth={1.9} />
                <span>{item.label}</span>
                {item.key === "notifications" && <i className="nav-dot" />}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-foot">
          <button
            className={activePage === "profile" ? "profile-card active" : "profile-card"}
            onClick={() => {
              setActivePage("profile");
              setSidebarOpen(false);
            }}
          >
            <div className="avatar">{user.nickname.slice(0, 1)}</div>
            <div>
              <strong>{user.nickname}</strong>
              <span>{user.role_name} · {user.team_name}</span>
            </div>
            <ChevronRight size={16} />
          </button>
          <button className="logout-button" onClick={logout}>
            <LogOut size={17} />
            退出登录
          </button>
        </div>
      </aside>

      {sidebarOpen && (
        <button
          className="sidebar-backdrop"
          onClick={() => setSidebarOpen(false)}
          aria-label="关闭导航"
        />
      )}

      <main className="main-shell">
        <header className="topbar">
          <button
            className="menu-button icon-button"
            onClick={() => setSidebarOpen(true)}
            aria-label="打开菜单"
          >
            <Menu size={22} />
          </button>
          <div className="page-heading">
            <span>{current.eyebrow}</span>
            <h1>{current.title}</h1>
          </div>
          <div className="topbar-actions">
            <div className="date-pill">
              <CalendarDays size={16} />
              {new Intl.DateTimeFormat("zh-CN", {
                month: "long",
                day: "numeric",
                weekday: "short",
              }).format(new Date())}
            </div>
            <button
              className="notification-button"
              onClick={() => setActivePage("notifications")}
              aria-label="查看消息"
            >
              <Bell size={19} />
              <span />
            </button>
            <button className="top-avatar" onClick={() => setActivePage("profile")}>
              {user.nickname.slice(0, 1)}
            </button>
          </div>
        </header>

        <section className="page-content">
          {activePage === "overview" && (
            <OverviewPage user={user} onNavigate={setActivePage} notify={notify} />
          )}
          {activePage === "reports" && <ReportsPage user={user} notify={notify} />}
          {activePage === "customers" && <CustomersPage notify={notify} />}
          {activePage === "cases" && <CasesPage notify={notify} />}
          {activePage === "ranking" && <RankingPage />}
          {activePage === "ai" && <AiPage notify={notify} />}
          {activePage === "notifications" && <NotificationsPage notify={notify} />}
          {activePage === "admin" && <AdminPage notify={notify} />}
          {activePage === "profile" && <ProfilePage user={user} notify={notify} />}
        </section>
      </main>

      <nav className="mobile-nav" aria-label="移动端导航">
        {visibleNav.slice(0, 5).map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.key}
              className={activePage === item.key ? "active" : ""}
              onClick={() => setActivePage(item.key)}
            >
              <Icon size={19} />
              <span>{item.label.replace("管理", "").replace("共享", "")}</span>
            </button>
          );
        })}
      </nav>

      <div className="toast-stack">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast ${toast.kind}`}>
            {toast.kind === "success" ? <CheckCircle2 size={18} /> : <CircleAlert size={18} />}
            {toast.message}
          </div>
        ))}
      </div>
    </div>
  );
}

function BootScreen() {
  return (
    <div className="boot-screen">
      <div className="brand-mark large">
        <HeartHandshake size={28} />
      </div>
      <strong>宫延楼门店超级 AI 系统</strong>
      <LoaderCircle className="spin" size={20} />
    </div>
  );
}

function LoginScreen({ onLogin }: { onLogin: (user: User) => void }) {
  const [username, setUsername] = useState("emp001");
  const [password, setPassword] = useState("123456");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const result = await api<{ token: string; user: User }>(
        "/api/auth/login",
        {
          method: "POST",
          body: JSON.stringify({ username, password }),
        },
        null,
      );
      storeToken(result.token);
      onLogin(result.user);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "登录失败");
    } finally {
      setLoading(false);
    }
  };

  const selectDemo = (account: string) => {
    setUsername(account);
    setPassword("123456");
    setError("");
  };

  return (
    <div className="login-page">
      <section className="login-story">
        <div className="login-brand">
          <div className="brand-mark">
            <HeartHandshake size={22} />
          </div>
          <div>
            <strong>宫延楼</strong>
            <span>门店超级 AI 系统</span>
          </div>
        </div>
        <div className="story-copy">
          <span className="eyebrow light">拓 · 留 · 锁 · 升</span>
          <h1>把每一次服务，<br />沉淀为持续增长。</h1>
          <p>
            一站式管理门店数据、客户跟进与团队经验，让经营判断有数据，让每次沟通有准备。
          </p>
        </div>
        <div className="story-dashboard">
          <div className="story-card main">
            <span>本月经营表现</span>
            <strong>¥ 286,540</strong>
            <i><ArrowUpRight size={14} /> 12.8%</i>
            <div className="mini-bars">
              {[34, 50, 42, 65, 55, 82, 72, 92].map((height, index) => (
                <b key={index} style={{ height: `${height}%` }} />
              ))}
            </div>
          </div>
          <div className="story-card floating">
            <Sparkles size={18} />
            <span>AI 门店诊断</span>
            <strong>今日有 3 条行动建议</strong>
          </div>
        </div>
        <span className="login-version">GYL Store OS · Version 1.0</span>
      </section>

      <section className="login-panel">
        <form className="login-form" onSubmit={submit}>
          <div className="mobile-login-brand">
            <div className="brand-mark"><HeartHandshake size={20} /></div>
            <strong>宫延楼</strong>
          </div>
          <span className="eyebrow">欢迎回来</span>
          <h2>登录工作台</h2>
          <p>使用分配给你的账号进入系统</p>

          <label>
            登录账号
            <div className="input-shell">
              <UserRound size={18} />
              <input
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                placeholder="请输入账号"
                autoComplete="username"
              />
            </div>
          </label>
          <label>
            登录密码
            <div className="input-shell">
              <WalletCards size={18} />
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="请输入密码"
                autoComplete="current-password"
              />
            </div>
          </label>
          {error && <div className="form-error"><CircleAlert size={16} />{error}</div>}
          <button className="primary-button login-submit" disabled={loading}>
            {loading ? <LoaderCircle className="spin" size={18} /> : "进入工作台"}
            {!loading && <ArrowRight size={18} />}
          </button>

          <div className="demo-box">
            <span>快速体验演示角色</span>
            <div>
              <button type="button" onClick={() => selectDemo("emp001")}>员工</button>
              <button type="button" onClick={() => selectDemo("manager")}>店长</button>
              <button type="button" onClick={() => selectDemo("admin")}>管理员</button>
            </div>
            <small>所有演示账号密码均为 123456</small>
          </div>
        </form>
      </section>
    </div>
  );
}

function OverviewPage({
  user,
  onNavigate,
  notify,
}: {
  user: User;
  onNavigate: (page: PageKey) => void;
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [period, setPeriod] = useState<"day" | "week" | "month">("week");
  const [data, setData] = useState<DashboardData | null>(null);
  const [scopes, setScopes] = useState<DashboardScopes | null>(null);
  const [scopeType, setScopeType] = useState("");
  const [scopeId, setScopeId] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api<DashboardScopes>("/api/dashboard/scopes")
      .then((result) => {
        setScopes(result);
        setScopeType(result.default.type);
        setScopeId(String(result.default.id));
      })
      .catch((error) => notify(error.message, "error"));
  }, [notify]);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams({ period });
    if (scopeType && scopeId) {
      params.set("scope_type", scopeType);
      params.set("scope_id", scopeId);
    }
    api<DashboardData>(`/api/dashboard/overview?${params}`)
      .then(setData)
      .catch((error) => notify(error.message, "error"))
      .finally(() => setLoading(false));
  }, [period, scopeType, scopeId, notify]);

  if (loading && !data) return <PageLoader label="正在汇总经营数据" />;
  if (!data) return <EmptyState title="暂无经营数据" description="完成日报后，这里将展示趋势与诊断。" />;

  const maxRevenue = Math.max(...data.trend.map((item) => item.revenue), 1);
  const pendingTasks = [
    { label: "完成今日日报", meta: "闭店前提交", page: "reports" as PageKey, done: false },
    { label: `跟进 ${data.customers.due || 0} 位临期客户`, meta: "AI 话术已准备", page: "customers" as PageKey, done: false },
    { label: "查看本周团队案例", meta: "新增 2 个复盘", page: "cases" as PageKey, done: true },
  ];
  const activeScopeLevel = scopes?.levels.find((level) => level.type === scopeType);

  const changeScopeType = (nextType: string) => {
    const level = scopes?.levels.find((item) => item.type === nextType);
    setScopeType(nextType);
    setScopeId(level?.options[0] ? String(level.options[0].id) : "");
  };

  return (
    <div className="overview-page">
      <div className="welcome-row">
        <div>
          <span className="eyebrow">你好，{user.nickname}</span>
          <h2>今天也一起把服务做得更好。</h2>
          <p>{data.scope.name} · {data.scope.label}数据更新至刚刚</p>
        </div>
        <div className="overview-control-stack">
          {user.role_level >= 2 && scopes && scopes.levels.length > 0 && (
            <div className="scope-selector">
              <span>数据范围</span>
              <label>
                <Building2 size={15} />
                <select
                  value={scopeType}
                  onChange={(event) => changeScopeType(event.target.value)}
                >
                  {scopes.levels.map((level) => (
                    <option key={level.type} value={level.type}>{level.label}</option>
                  ))}
                </select>
              </label>
              <label>
                <UsersRound size={15} />
                <select
                  value={scopeId}
                  onChange={(event) => setScopeId(event.target.value)}
                >
                  {(activeScopeLevel?.options || []).map((option) => (
                    <option key={option.id} value={option.id}>{option.name}</option>
                  ))}
                </select>
              </label>
            </div>
          )}
          <SegmentedControl
            value={period}
            onChange={(value) => setPeriod(value as typeof period)}
            options={[
              { value: "day", label: "今日" },
              { value: "week", label: "本周" },
              { value: "month", label: "本月" },
            ]}
          />
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard
          icon={WalletCards}
          label="经营收入"
          value={formatMoney(data.metrics.revenue)}
          delta="+12.8%"
          tone="green"
        />
        <MetricCard
          icon={UsersRound}
          label="新客进店"
          value={`${data.metrics.new_visitors}`}
          unit="人"
          delta="+8.4%"
          tone="amber"
        />
        <MetricCard
          icon={Target}
          label="有效邀约"
          value={`${data.metrics.invites}`}
          unit="人"
          delta="+5.2%"
          tone="blue"
        />
        <MetricCard
          icon={MessageSquareText}
          label="新增微信"
          value={`${data.metrics.new_wechat}`}
          unit="人"
          delta="+16.1%"
          tone="rose"
        />
      </div>

      <div className="dashboard-grid">
        <section className="panel revenue-panel">
          <PanelHeader
            title="经营趋势"
            subtitle="收入与新客走势"
            action={<button className="text-button">查看明细 <ChevronRight size={15} /></button>}
          />
          <div className="chart-legend">
            <span><i className="legend-dot primary" />经营收入</span>
            <span><i className="legend-dot muted" />新客数量</span>
          </div>
          <div className="bar-chart" aria-label="经营收入趋势图">
            <div className="chart-y-labels">
              <span>{formatMoney(maxRevenue)}</span>
              <span>{formatMoney(maxRevenue / 2)}</span>
              <span>¥0</span>
            </div>
            <div className="bars-area">
              {[0, 1, 2].map((line) => <i key={line} className="grid-line" />)}
              {data.trend.map((item) => (
                <div className="bar-column" key={item.report_date}>
                  <div className="bar-value">{formatMoney(item.revenue)}</div>
                  <div
                    className="chart-bar"
                    style={{ height: `${Math.max((item.revenue / maxRevenue) * 82, 8)}%` }}
                  >
                    <span style={{ height: `${Math.min(item.visitors * 5, 85)}%` }} />
                  </div>
                  <small>{shortDate(item.report_date)}</small>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="panel ai-insight-panel">
          <div className="ai-panel-heading">
            <div className="ai-orb"><Sparkles size={20} /></div>
            <div>
              <span>AI 今日洞察</span>
              <h3>门店经营诊断</h3>
            </div>
            <span className="grade-badge">{data.diagnosis?.grade || "待生成"}</span>
          </div>
          <p className="ai-summary">
            {data.diagnosis?.summary || "完成更多日报后，AI 将生成门店诊断。"}
          </p>
          <div className="insight-list">
            {(data.diagnosis?.details.actions || []).slice(0, 3).map((action, index) => (
              <div key={action}>
                <span>{index + 1}</span>
                <p>{action}</p>
              </div>
            ))}
          </div>
          <button className="soft-button full" onClick={() => onNavigate("ai")}>
            查看完整诊断 <ArrowRight size={16} />
          </button>
        </section>

        <section className="panel todo-panel">
          <PanelHeader title="今日待办" subtitle={`${pendingTasks.filter((item) => !item.done).length} 项待完成`} />
          <div className="todo-list">
            {pendingTasks.map((task) => (
              <button key={task.label} onClick={() => onNavigate(task.page)}>
                <span className={task.done ? "todo-check done" : "todo-check"}>
                  {task.done && <Check size={13} />}
                </span>
                <div>
                  <strong>{task.label}</strong>
                  <small>{task.meta}</small>
                </div>
                <ChevronRight size={16} />
              </button>
            ))}
          </div>
        </section>

        <section className="panel ranking-preview">
          <PanelHeader
            title="本周门店之星"
            subtitle="按经营收入"
            action={<button className="text-button" onClick={() => onNavigate("ranking")}>完整榜单 <ChevronRight size={15} /></button>}
          />
          <div className="mini-ranking">
            {data.top_staff.slice(0, 4).map((staff, index) => (
              <div key={staff.nickname}>
                <span className={`rank-number rank-${index + 1}`}>{index + 1}</span>
                <div className="mini-avatar">{staff.nickname.slice(0, 1)}</div>
                <strong>{staff.nickname}</strong>
                <b>{formatMoney(staff.revenue)}</b>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
  unit,
  delta,
  tone,
}: {
  icon: typeof Activity;
  label: string;
  value: string;
  unit?: string;
  delta: string;
  tone: string;
}) {
  return (
    <article className={`metric-card ${tone}`}>
      <div className="metric-top">
        <span className="metric-icon"><Icon size={19} /></span>
        <span className="delta"><ArrowUpRight size={13} />{delta}</span>
      </div>
      <span className="metric-label">{label}</span>
      <strong>{value}<small>{unit}</small></strong>
      <span className="metric-foot">较上一周期</span>
    </article>
  );
}

function ReportsPage({
  user,
  notify,
}: {
  user: User;
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const emptyReport = {
    report_date: todayString(),
    new_visitor_count: 0,
    new_deal_amount: 0,
    new_upgrade_amount: 0,
    invite_count: 0,
    old_consume_count: 0,
    old_renew_count: 0,
    old_renew_amount: 0,
    outreach_count: 0,
    new_wechat_count: 0,
    video_publish_count: 0,
    douyin_review_count: 0,
    meituan_review_count: 0,
    note: "",
  };
  const [form, setForm] = useState(emptyReport);
  const [reports, setReports] = useState<DailyReport[]>([]);
  const [missing, setMissing] = useState<Array<{ id: number; nickname: string }>>([]);
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    api<DailyReport[]>("/api/daily-reports?limit=12")
      .then(setReports)
      .catch((error) => notify(error.message, "error"));
    if (user.role_level >= 2) {
      api<Array<{ id: number; nickname: string }>>("/api/daily-reports/missing")
        .then(setMissing)
        .catch(() => setMissing([]));
    }
  }, [notify, user.role_level]);

  useEffect(load, [load]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await api("/api/daily-reports", {
        method: "POST",
        body: JSON.stringify(form),
      });
      notify("今日日报已保存，经营看板已同步更新");
      load();
    } catch (error) {
      notify(error instanceof Error ? error.message : "保存失败", "error");
    } finally {
      setSaving(false);
    }
  };

  const groups = [
    {
      title: "新客与成交",
      hint: "今天有多少新客户来到门店，并产生了多少成交",
      fields: [
        ["new_visitor_count", "新客进店", "人"],
        ["new_deal_amount", "新客成交", "元"],
        ["new_upgrade_amount", "新客升单", "元"],
        ["invite_count", "有效邀约", "人"],
      ],
    },
    {
      title: "老客经营",
      hint: "记录老客耗卡与复购情况",
      fields: [
        ["old_consume_count", "老客耗卡", "人"],
        ["old_renew_count", "老客续卡", "人"],
        ["old_renew_amount", "续卡金额", "元"],
      ],
    },
    {
      title: "拓客与内容",
      hint: "记录线下触达和内容平台运营",
      fields: [
        ["outreach_count", "地推份数", "份"],
        ["new_wechat_count", "新增微信", "人"],
        ["video_publish_count", "视频发布", "条"],
        ["douyin_review_count", "抖音好评", "条"],
        ["meituan_review_count", "美团好评", "条"],
      ],
    },
  ];

  return (
    <div className="reports-layout">
      <form className="panel report-form" onSubmit={submit}>
        <div className="report-form-top">
          <div>
            <span className="status-dot" />
            <span>今日填报</span>
            <h2>{new Intl.DateTimeFormat("zh-CN", { month: "long", day: "numeric" }).format(new Date(form.report_date))}</h2>
          </div>
          <label className="date-input">
            <CalendarDays size={17} />
            <input
              type="date"
              value={form.report_date}
              onChange={(event) => setForm({ ...form, report_date: event.target.value })}
            />
          </label>
        </div>

        <div className="form-progress">
          <span style={{ width: "72%" }} />
        </div>
        <p className="form-progress-label">12 项核心数据 · 支持重复保存更新</p>

        {groups.map((group, groupIndex) => (
          <fieldset className="report-group" key={group.title}>
            <legend>
              <span>{groupIndex + 1}</span>
              <div><strong>{group.title}</strong><small>{group.hint}</small></div>
            </legend>
            <div className="report-fields">
              {group.fields.map(([key, label, unit]) => (
                <label key={key}>
                  {label}
                  <div className="number-input">
                    <input
                      type="number"
                      min="0"
                      step={unit === "元" ? "0.01" : "1"}
                      value={String(form[key as keyof typeof form])}
                      onChange={(event) =>
                        setForm({
                          ...form,
                          [key]: Number(event.target.value),
                        })
                      }
                    />
                    <span>{unit}</span>
                  </div>
                </label>
              ))}
            </div>
          </fieldset>
        ))}

        <label className="note-field">
          今日备注
          <textarea
            value={form.note}
            onChange={(event) => setForm({ ...form, note: event.target.value })}
            placeholder="记录特殊情况、客户反馈或需要店长关注的问题…"
          />
        </label>
        <div className="form-actions">
          <span><CheckCircle2 size={17} />数据仅对权限范围内成员可见</span>
          <button className="primary-button" disabled={saving}>
            {saving ? <LoaderCircle className="spin" size={17} /> : <ClipboardPenLine size={17} />}
            保存今日日报
          </button>
        </div>
      </form>

      <aside className="reports-side">
        {user.role_level >= 2 && (
          <section className="panel missing-card">
            <PanelHeader title="未填报提醒" subtitle="今日员工日报" />
            <strong className="missing-count">{missing.length}<small>人</small></strong>
            {missing.length ? (
              <div className="missing-list">
                {missing.map((item) => (
                  <div key={item.id}>
                    <span>{item.nickname.slice(0, 1)}</span>
                    <strong>{item.nickname}</strong>
                    <small>待提交</small>
                  </div>
                ))}
              </div>
            ) : (
              <p className="all-done"><CheckCircle2 size={17} />员工均已完成填报</p>
            )}
          </section>
        )}

        <section className="panel history-card">
          <PanelHeader title="最近日报" subtitle="最新 12 条记录" />
          <div className="report-history">
            {reports.slice(0, 8).map((report) => (
              <div key={report.id}>
                <span className="history-date">
                  <strong>{new Date(report.report_date).getDate()}</strong>
                  <small>{new Date(report.report_date).getMonth() + 1}月</small>
                </span>
                <div>
                  <strong>{report.nickname}</strong>
                  <small>新客 {report.new_visitor_count} · 邀约 {report.invite_count}</small>
                </div>
                <b>{formatMoney(
                  report.new_deal_amount +
                  report.new_upgrade_amount +
                  report.old_renew_amount,
                )}</b>
              </div>
            ))}
          </div>
        </section>
      </aside>
    </div>
  );
}

function CustomersPage({
  notify,
}: {
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selected, setSelected] = useState<Customer | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (statusFilter) params.set("customer_status", statusFilter);
    api<Customer[]>(`/api/customers?${params}`)
      .then(setCustomers)
      .catch((error) => notify(error.message, "error"))
      .finally(() => setLoading(false));
  }, [notify, search, statusFilter]);

  useEffect(() => {
    const timeout = window.setTimeout(load, 220);
    return () => window.clearTimeout(timeout);
  }, [load]);

  const dueCount = customers.filter((item) => {
    const due = new Date(item.next_follow_up_date);
    return due.getTime() <= TODAY_TIME + 2 * 86400000;
  }).length;

  return (
    <div>
      <div className="summary-strip">
        <div><span className="summary-icon green"><UsersRound size={19} /></span><p>客户总数<strong>{customers.length}</strong></p></div>
        <div><span className="summary-icon amber"><Clock3 size={19} /></span><p>近期需跟进<strong>{dueCount}</strong></p></div>
        <div><span className="summary-icon rose"><Target size={19} /></span><p>重点客户<strong>{customers.filter((item) => item.status === "重点客户").length}</strong></p></div>
        <button className="primary-button" onClick={() => setShowCreate(true)}>
          <UserPlus size={17} />录入新客户
        </button>
      </div>

      <section className="panel customer-panel">
        <div className="table-toolbar">
          <div>
            <h2>客户档案</h2>
            <span>管理客户画像与跟进节点</span>
          </div>
          <div className="toolbar-filters">
            <label className="search-box">
              <Search size={17} />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="搜索姓名、手机号或标签"
              />
            </label>
            <label className="select-box">
              <Filter size={16} />
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
                <option value="">全部状态</option>
                <option>重点客户</option>
                <option>跟进中</option>
                <option>待回访</option>
                <option>已成交</option>
              </select>
            </label>
          </div>
        </div>

        {loading ? (
          <PageLoader label="正在加载客户档案" compact />
        ) : customers.length === 0 ? (
          <EmptyState title="没有匹配的客户" description="调整筛选条件，或录入一位新客户。" />
        ) : (
          <div className="customer-table">
            <div className="table-head">
              <span>客户</span><span>画像标签</span><span>负责人</span><span>下次跟进</span><span>状态</span><span />
            </div>
            {customers.map((customer) => (
              <button className="table-row" key={customer.id} onClick={() => setSelected(customer)}>
                <span className="customer-cell">
                  <i className={customer.customer_type === "小儿" ? "child" : ""}>{customer.name.slice(0, 1)}</i>
                  <span><strong>{customer.name}</strong><small>{customer.phone_mask} · {customer.customer_type}</small></span>
                </span>
                <span className="tag-cell">
                  {customer.tags.slice(0, 2).map((tag) => <i key={tag}>{tag}</i>)}
                </span>
                <span>{customer.owner_name}</span>
                <span><strong>{shortDate(customer.next_follow_up_date)}</strong><small>提前 {customer.remind_days} 天提醒</small></span>
                <span><StatusBadge status={customer.status} /></span>
                <span><ChevronRight size={17} /></span>
              </button>
            ))}
          </div>
        )}
      </section>

      {showCreate && (
        <CustomerCreateModal
          onClose={() => setShowCreate(false)}
          onCreated={() => {
            setShowCreate(false);
            notify("客户档案已建立，AI 跟进话术已同步生成");
            load();
          }}
          notify={notify}
        />
      )}
      {selected && (
        <CustomerDrawer
          customer={selected}
          onClose={() => setSelected(null)}
          notify={notify}
          onUpdated={load}
        />
      )}
    </div>
  );
}

function CustomerCreateModal({
  onClose,
  onCreated,
  notify,
}: {
  onClose: () => void;
  onCreated: () => void;
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [form, setForm] = useState({
    customer_type: "成人",
    name: "",
    gender: "女",
    age: "",
    phone: "",
    region: "",
    tags: "",
    follow_up_cycle: "7天",
    remind_days: "1",
    next_follow_up_date: NEXT_WEEK_DATE,
    health_need: "",
    decision_owner: "本人",
  });
  const [saving, setSaving] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await api("/api/customers", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          age: form.age ? Number(form.age) : null,
          remind_days: Number(form.remind_days),
          tags: form.tags.split(/[,，]/).map((tag) => tag.trim()).filter(Boolean),
          extra_info: {
            健康诉求: form.health_need,
            消费决策: form.decision_owner,
          },
        }),
      });
      onCreated();
    } catch (error) {
      notify(error instanceof Error ? error.message : "客户录入失败", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal title="录入客户档案" subtitle="建立画像后，系统将自动生成跟进建议" onClose={onClose} wide>
      <form className="modal-form" onSubmit={submit}>
        <div className="type-switch">
          {["成人", "小儿"].map((type) => (
            <button
              type="button"
              key={type}
              className={form.customer_type === type ? "active" : ""}
              onClick={() => setForm({ ...form, customer_type: type })}
            >
              {type === "成人" ? <UserRound size={18} /> : <HeartHandshake size={18} />}
              {type}客户
            </button>
          ))}
        </div>
        <div className="form-section-title"><span>01</span><div><strong>基础身份</strong><small>客户的基础联系信息</small></div></div>
        <div className="form-grid">
          <FormField label="姓名" required>
            <input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="请输入客户姓名" />
          </FormField>
          <FormField label="性别">
            <select value={form.gender} onChange={(event) => setForm({ ...form, gender: event.target.value })}><option>女</option><option>男</option></select>
          </FormField>
          <FormField label="年龄">
            <input type="number" min="0" value={form.age} onChange={(event) => setForm({ ...form, age: event.target.value })} placeholder="请输入年龄" />
          </FormField>
          <FormField label="联系电话">
            <input value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} placeholder="系统将自动脱敏" />
          </FormField>
          <FormField label="所在地区">
            <input value={form.region} onChange={(event) => setForm({ ...form, region: event.target.value })} placeholder="如：杭州·西湖" />
          </FormField>
          <FormField label="画像标签">
            <input value={form.tags} onChange={(event) => setForm({ ...form, tags: event.target.value })} placeholder="多个标签用逗号分隔" />
          </FormField>
        </div>
        <div className="form-section-title"><span>02</span><div><strong>健康与消费</strong><small>用于生成个性化沟通建议</small></div></div>
        <div className="form-grid">
          <FormField label="核心健康诉求">
            <input value={form.health_need} onChange={(event) => setForm({ ...form, health_need: event.target.value })} placeholder="如：肩颈、睡眠、脾胃" />
          </FormField>
          <FormField label="消费决策权">
            <select value={form.decision_owner} onChange={(event) => setForm({ ...form, decision_owner: event.target.value })}>
              <option>本人</option><option>父母</option><option>对象</option><option>共同决策</option>
            </select>
          </FormField>
          <FormField label="跟进周期">
            <select value={form.follow_up_cycle} onChange={(event) => setForm({ ...form, follow_up_cycle: event.target.value })}>
              <option>3天</option><option>5天</option><option>7天</option><option>14天</option><option>30天</option>
            </select>
          </FormField>
          <FormField label="下次跟进">
            <input type="date" value={form.next_follow_up_date} onChange={(event) => setForm({ ...form, next_follow_up_date: event.target.value })} />
          </FormField>
        </div>
        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose}>取消</button>
          <button className="primary-button" disabled={saving}>{saving ? <LoaderCircle className="spin" size={17} /> : <UserPlus size={17} />}建立客户档案</button>
        </div>
      </form>
    </Modal>
  );
}

function CustomerDrawer({
  customer,
  onClose,
  notify,
  onUpdated,
}: {
  customer: Customer;
  onClose: () => void;
  notify: (message: string, kind?: Toast["kind"]) => void;
  onUpdated: () => void;
}) {
  const [script, setScript] = useState("");
  const [loadingScript, setLoadingScript] = useState(false);
  const [nextDate, setNextDate] = useState(customer.next_follow_up_date);

  const generateScript = async () => {
    setLoadingScript(true);
    try {
      const result = await api<{ script: string }>(`/api/customers/${customer.id}/ai-script`);
      setScript(result.script);
    } catch (error) {
      notify(error instanceof Error ? error.message : "话术生成失败", "error");
    } finally {
      setLoadingScript(false);
    }
  };

  const saveFollowUp = async () => {
    try {
      await api(`/api/customers/${customer.id}/follow-up`, {
        method: "POST",
        body: JSON.stringify({ scheduled_date: nextDate, remind_days: customer.remind_days }),
      });
      notify("新的跟进节点已保存");
      onUpdated();
    } catch (error) {
      notify(error instanceof Error ? error.message : "保存失败", "error");
    }
  };

  return (
    <div className="drawer-layer">
      <button className="drawer-backdrop" onClick={onClose} aria-label="关闭客户详情" />
      <aside className="customer-drawer">
        <button className="drawer-close icon-button" onClick={onClose}><X size={20} /></button>
        <div className="drawer-profile">
          <div className="profile-avatar">{customer.name.slice(0, 1)}</div>
          <div>
            <span>{customer.customer_type}客户 · {customer.gender} · {customer.age}岁</span>
            <h2>{customer.name}</h2>
            <p><Phone size={14} />{customer.phone_mask}　{customer.region}</p>
          </div>
          <StatusBadge status={customer.status} />
        </div>
        <div className="drawer-tags">
          {customer.tags.map((tag) => <span key={tag}>{tag}</span>)}
        </div>
        <div className="profile-facts">
          <div><span>负责人</span><strong>{customer.owner_name}</strong></div>
          <div><span>跟进周期</span><strong>{customer.follow_up_cycle}</strong></div>
          <div><span>上次跟进</span><strong>{shortDate(customer.last_follow_up_date)}</strong></div>
          <div><span>下次跟进</span><strong>{shortDate(customer.next_follow_up_date)}</strong></div>
        </div>
        <section className="drawer-section">
          <h3>客户画像</h3>
          <div className="detail-list">
            {Object.entries(customer.extra_info || {}).map(([key, value]) => (
              <div key={key}><span>{key}</span><strong>{value}</strong></div>
            ))}
          </div>
        </section>
        <section className="drawer-section ai-script-card">
          <div>
            <span className="ai-orb small"><Sparkles size={16} /></span>
            <h3>AI 跟进话术</h3>
            <button onClick={generateScript} disabled={loadingScript}>
              {loadingScript ? <LoaderCircle className="spin" size={15} /> : <RefreshCw size={15} />}
              {script ? "重新生成" : "生成话术"}
            </button>
          </div>
          {script ? <p>{script}</p> : <span>结合客户画像与个人沟通风格生成专属话术。</span>}
        </section>
        <section className="drawer-section">
          <h3>设置下次跟进</h3>
          <div className="inline-form">
            <input type="date" value={nextDate} onChange={(event) => setNextDate(event.target.value)} />
            <button className="primary-button" onClick={saveFollowUp}>保存节点</button>
          </div>
        </section>
      </aside>
    </div>
  );
}

function CasesPage({
  notify,
}: {
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState<CaseItem | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    api<CaseItem[]>(`/api/cases${filter ? `?result_type=${filter}` : ""}`)
      .then(setCases)
      .catch((error) => notify(error.message, "error"))
      .finally(() => setLoading(false));
  }, [filter, notify]);
  useEffect(load, [load]);

  return (
    <div>
      <div className="feature-hero case-hero">
        <div>
          <span className="eyebrow light">团队案例库</span>
          <h2>让一次好服务，成为团队共同的方法。</h2>
          <p>上传沟通文字或录音转写，AI 自动提炼成交亮点与改进建议。</p>
        </div>
        <button className="light-button" onClick={() => setShowCreate(true)}><Plus size={17} />上传案例</button>
        <div className="hero-stat"><strong>{cases.length}</strong><span>团队案例</span></div>
        <div className="hero-stat"><strong>{cases.filter((item) => item.result_type === "已成交").length}</strong><span>成交复盘</span></div>
      </div>

      <div className="section-heading-row">
        <div><h2>最新案例</h2><span>按最新上传时间排序</span></div>
        <SegmentedControl
          value={filter}
          onChange={setFilter}
          options={[
            { value: "", label: "全部" },
            { value: "已成交", label: "已成交" },
            { value: "未成交", label: "未成交" },
          ]}
        />
      </div>

      {loading ? <PageLoader label="正在加载团队案例" /> : (
        <div className="case-grid">
          {cases.map((item) => (
            <button className="case-card panel" key={item.id} onClick={() => setSelected(item)}>
              <div className="case-card-top">
                <span className={`result-icon ${item.result_type === "已成交" ? "success" : "pending"}`}>
                  {item.result_type === "已成交" ? <CheckCircle2 size={19} /> : <MessageSquareText size={19} />}
                </span>
                <StatusBadge status={item.result_type} />
                <small>{shortDate(item.created_at)}</small>
              </div>
              <h3>{item.title}</h3>
              <p>{item.content}</p>
              <div className="case-ai-preview">
                <Sparkles size={15} />
                <span>{item.ai_analysis}</span>
              </div>
              <footer>
                <span className="mini-avatar">{item.uploader_name?.slice(0, 1)}</span>
                <strong>{item.uploader_name}</strong>
                <small>{item.store_name}</small>
                {item.amount > 0 && <b>{formatMoney(item.amount)}</b>}
              </footer>
            </button>
          ))}
        </div>
      )}

      {showCreate && (
        <CaseCreateModal
          onClose={() => setShowCreate(false)}
          onCreated={() => {
            setShowCreate(false);
            notify("案例已上传，AI 复盘已生成");
            load();
          }}
          notify={notify}
        />
      )}
      {selected && (
        <Modal title={selected.title} subtitle={`${selected.uploader_name} · ${selected.store_name}`} onClose={() => setSelected(null)} wide>
          <div className="case-detail">
            <div className="case-detail-meta">
              <StatusBadge status={selected.result_type} />
              <span>{selected.customer_name || "未填写客户"}</span>
              <span>{selected.content_type}</span>
              {selected.amount > 0 && <strong>{formatMoney(selected.amount)}</strong>}
            </div>
            <section><h3>案例内容</h3><p>{selected.content}</p></section>
            <section className="analysis-result"><Sparkles size={19} /><div><h3>AI 复盘结论</h3><p>{selected.ai_analysis}</p></div></section>
          </div>
        </Modal>
      )}
    </div>
  );
}

function CaseCreateModal({
  onClose,
  onCreated,
  notify,
}: {
  onClose: () => void;
  onCreated: () => void;
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [form, setForm] = useState({
    title: "",
    customer_name: "",
    result_type: "已成交",
    amount: "",
    content_type: "文字",
    content: "",
    visibility: "团队可见",
  });
  const [saving, setSaving] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await api("/api/cases", {
        method: "POST",
        body: JSON.stringify({ ...form, amount: Number(form.amount || 0) }),
      });
      onCreated();
    } catch (error) {
      notify(error instanceof Error ? error.message : "上传失败", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal title="上传团队案例" subtitle="当前版本支持文字或录音转写文本" onClose={onClose} wide>
      <form className="modal-form" onSubmit={submit}>
        <div className="form-grid">
          <FormField label="案例标题" required full>
            <input required value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="用一句话概括案例重点" />
          </FormField>
          <FormField label="客户称呼"><input value={form.customer_name} onChange={(event) => setForm({ ...form, customer_name: event.target.value })} placeholder="支持使用化名" /></FormField>
          <FormField label="结果">
            <select value={form.result_type} onChange={(event) => setForm({ ...form, result_type: event.target.value })}><option>已成交</option><option>未成交</option></select>
          </FormField>
          <FormField label="成交金额"><input type="number" value={form.amount} onChange={(event) => setForm({ ...form, amount: event.target.value })} placeholder="未成交可填 0" /></FormField>
          <FormField label="内容类型">
            <select value={form.content_type} onChange={(event) => setForm({ ...form, content_type: event.target.value })}><option>文字</option><option>录音转写</option></select>
          </FormField>
          <FormField label="可见范围">
            <select value={form.visibility} onChange={(event) => setForm({ ...form, visibility: event.target.value })}><option>团队可见</option><option>门店可见</option><option>仅自己</option></select>
          </FormField>
          <FormField label="沟通内容" required full>
            <textarea required value={form.content} onChange={(event) => setForm({ ...form, content: event.target.value })} placeholder="粘贴沟通记录或录音转写文本，AI 将根据结果进行分析…" rows={7} />
          </FormField>
        </div>
        <div className="modal-actions"><button type="button" className="ghost-button" onClick={onClose}>取消</button><button className="primary-button" disabled={saving}>{saving ? <LoaderCircle className="spin" size={17} /> : <Sparkles size={17} />}上传并分析</button></div>
      </form>
    </Modal>
  );
}

function RankingPage() {
  const [period, setPeriod] = useState("week");
  const [metric, setMetric] = useState("revenue");
  const [items, setItems] = useState<RankingItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api<{ items: RankingItem[] }>(`/api/rankings?period=${period}&metric=${metric}`)
      .then((result) => setItems(result.items))
      .finally(() => setLoading(false));
  }, [period, metric]);

  const metricLabels: Record<string, string> = {
    revenue: "经营收入",
    visitors: "新客进店",
    invites: "有效邀约",
    renewals: "续卡人数",
    wechat: "新增微信",
  };
  const formatValue = (value: number) => metric === "revenue" ? formatMoney(value) : `${value} 人`;

  return (
    <div>
      <div className="ranking-controls panel">
        <div>
          <span>榜单周期</span>
          <SegmentedControl value={period} onChange={setPeriod} options={[{ value: "day", label: "日榜" }, { value: "week", label: "周榜" }, { value: "month", label: "月榜" }]} />
        </div>
        <label className="select-box wide"><Filter size={16} /><select value={metric} onChange={(event) => setMetric(event.target.value)}>{Object.entries(metricLabels).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
      </div>

      {loading ? <PageLoader label="正在生成榜单" /> : items.length === 0 ? (
        <EmptyState title="暂无榜单数据" description="提交日报后即可参与排行。" />
      ) : (
        <>
          <div className="podium">
            {[items[1], items[0], items[2]].filter(Boolean).map((item, visualIndex) => {
              const place = visualIndex === 0 ? 2 : visualIndex === 1 ? 1 : 3;
              return (
                <div className={`podium-item place-${place}`} key={item.id}>
                  {place === 1 && <Trophy className="crown" size={27} />}
                  <div className="podium-avatar">{item.nickname.slice(0, 1)}<span>{place}</span></div>
                  <strong>{item.nickname}</strong>
                  <small>{item.store_name}</small>
                  <b>{formatValue(item.value)}</b>
                  <i />
                </div>
              );
            })}
          </div>
          <section className="panel ranking-list">
            <PanelHeader title={`${metricLabels[metric]}完整榜单`} subtitle={`${period === "day" ? "今日" : period === "week" ? "本周" : "本月"}实时数据`} />
            {items.map((item) => (
              <div className={item.is_me ? "ranking-row is-me" : "ranking-row"} key={item.id}>
                <span className={`rank-number rank-${item.rank}`}>{item.rank}</span>
                <span className="mini-avatar">{item.nickname.slice(0, 1)}</span>
                <div><strong>{item.nickname}{item.is_me && <i>我</i>}</strong><small>{item.store_name}</small></div>
                <b>{formatValue(item.value)}</b>
                <span className="trend-up"><ArrowUpRight size={14} />{Math.max(2, 13 - item.rank * 2)}%</span>
              </div>
            ))}
          </section>
        </>
      )}
    </div>
  );
}

function AiPage({
  notify,
}: {
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [diagnosis, setDiagnosis] = useState<DashboardData["diagnosis"]>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [diagnosisResult, planResult] = await Promise.all([
        api<NonNullable<DashboardData["diagnosis"]>>("/api/ai/diagnosis"),
        api<Plan[]>("/api/ai/plans"),
      ]);
      setDiagnosis(diagnosisResult);
      setPlans(planResult);
    } catch (error) {
      notify(error instanceof Error ? error.message : "AI 数据加载失败", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);
  useEffect(() => { load(); }, [load]);

  const regenerate = async () => {
    setGenerating(true);
    try {
      const result = await api<NonNullable<DashboardData["diagnosis"]>>("/api/ai/diagnosis", { method: "POST" });
      setDiagnosis(result);
      notify("新的门店诊断已生成");
    } catch (error) {
      notify(error instanceof Error ? error.message : "生成失败", "error");
    } finally {
      setGenerating(false);
    }
  };

  const updatePlan = async (plan: Plan, nextStatus: string) => {
    try {
      await api(`/api/ai/plans/${plan.id}/feedback`, {
        method: "POST",
        body: JSON.stringify({ status: nextStatus }),
      });
      notify(`方案已更新为“${nextStatus}”`);
      load();
    } catch (error) {
      notify(error instanceof Error ? error.message : "更新失败", "error");
    }
  };

  if (loading) return <PageLoader label="AI 正在读取经营数据" />;
  return (
    <div className="ai-page">
      <section className="ai-diagnosis-hero">
        <div className="ai-hero-copy">
          <span className="eyebrow light"><Sparkles size={15} />门店智能诊断</span>
          <h2>{diagnosis?.grade || "待诊断"}</h2>
          <p>{diagnosis?.summary}</p>
          <button className="light-button" onClick={regenerate} disabled={generating}>{generating ? <LoaderCircle className="spin" size={17} /> : <RefreshCw size={17} />}重新生成诊断</button>
        </div>
        <div className="health-ring"><div><strong>82</strong><span>经营健康度</span></div></div>
      </section>

      <div className="diagnosis-grid">
        <DiagnosisCard title="优势表现" icon={ArrowUpRight} tone="green" items={diagnosis?.details.strengths || []} />
        <DiagnosisCard title="风险提醒" icon={CircleAlert} tone="amber" items={diagnosis?.details.risks || []} />
        <DiagnosisCard title="行动建议" icon={Zap} tone="blue" items={diagnosis?.details.actions || []} />
      </div>

      <div className="section-heading-row plan-heading">
        <div><span className="eyebrow">运营方案</span><h2>把诊断变成可执行的动作</h2></div>
        <span className="mode-badge"><Sparkles size={14} />本地模拟 AI</span>
      </div>
      <div className="plan-list">
        {plans.map((plan) => (
          <article className="panel plan-card" key={plan.id}>
            <div className="plan-number">{String(plan.id).padStart(2, "0")}</div>
            <div className="plan-main">
              <div className="plan-title"><div><span>{plan.store_name}</span><h3>{plan.title}</h3></div><StatusBadge status={plan.status} /></div>
              <div className="problem-box"><CircleAlert size={16} /><span><strong>关键问题</strong>{plan.problem}</span></div>
              <div className="plan-steps">
                {plan.steps.map((step, index) => <div key={step}><span>{index + 1}</span><p>{step}</p></div>)}
              </div>
              <div className="outcome"><Target size={17} /><span><strong>预期结果</strong>{plan.expected_outcome}</span></div>
              <footer><span>已优化 {plan.feedback_count} 次</span><div>{plan.status !== "已完成" && <button className="ghost-button" onClick={() => updatePlan(plan, "已拒绝")}>需要优化</button>}<button className="primary-button" onClick={() => updatePlan(plan, plan.status === "执行中" ? "已完成" : "执行中")}>{plan.status === "执行中" ? "标记完成" : "开始执行"}</button></div></footer>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}

function DiagnosisCard({
  title,
  icon: Icon,
  tone,
  items,
}: {
  title: string;
  icon: typeof Activity;
  tone: string;
  items: string[];
}) {
  return (
    <section className={`panel diagnosis-card ${tone}`}>
      <div><span><Icon size={18} /></span><h3>{title}</h3></div>
      {items.map((item) => <p key={item}><CheckCircle2 size={15} />{item}</p>)}
    </section>
  );
}

function NotificationsPage({
  notify,
}: {
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [filter, setFilter] = useState("all");

  const load = useCallback(() => {
    api<NotificationItem[]>("/api/notifications")
      .then(setItems)
      .catch((error) => notify(error.message, "error"));
  }, [notify]);
  useEffect(load, [load]);

  const markRead = async (item: NotificationItem) => {
    if (item.is_read) return;
    await api(`/api/notifications/${item.id}/read`, { method: "PUT" });
    load();
  };
  const visible = filter === "unread" ? items.filter((item) => !item.is_read) : items;
  const icons: Record<string, typeof Bell> = {
    follow_up: Phone,
    report: FileText,
    case: BookOpenText,
    missing: Clock3,
  };

  return (
    <section className="panel notifications-panel">
      <div className="table-toolbar">
        <div><h2>全部消息</h2><span>{items.filter((item) => !item.is_read).length} 条未读提醒</span></div>
        <SegmentedControl value={filter} onChange={setFilter} options={[{ value: "all", label: "全部" }, { value: "unread", label: "未读" }]} />
      </div>
      <div className="notification-list">
        {visible.map((item) => {
          const Icon = icons[item.type] || Bell;
          return (
            <button key={item.id} className={item.is_read ? "read" : ""} onClick={() => markRead(item)}>
              <span className="notification-icon"><Icon size={19} /></span>
              <div><strong>{item.title}</strong><p>{item.content}</p><small>{shortDate(item.created_at)}</small></div>
              {!item.is_read && <i />}
              <ChevronRight size={17} />
            </button>
          );
        })}
      </div>
      {visible.length === 0 && <EmptyState title="没有未读消息" description="新的经营提醒会出现在这里。" />}
    </section>
  );
}

function AdminPage({
  notify,
}: {
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [tab, setTab] = useState("users");
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [stores, setStores] = useState<Array<Record<string, string | number>>>([]);
  const [teams, setTeams] = useState<Array<{
    id: number;
    name: string;
    shareholder_name: string;
    store_count: number;
    user_count: number;
  }>>([]);
  const [configs, setConfigs] = useState<Array<{ config_key: string; config_value: string; description: string }>>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [editingTeam, setEditingTeam] = useState<{ id: number; name: string } | null>(null);

  const load = useCallback(async () => {
    try {
      const [userResult, storeResult, teamResult, configResult] = await Promise.all([
        api<AdminUser[]>("/api/admin/users"),
        api<Array<Record<string, string | number>>>("/api/admin/stores"),
        api<Array<{
          id: number;
          name: string;
          shareholder_name: string;
          store_count: number;
          user_count: number;
        }>>("/api/admin/teams"),
        api<Array<{ config_key: string; config_value: string; description: string }>>("/api/admin/config"),
      ]);
      setUsers(userResult);
      setStores(storeResult);
      setTeams(teamResult);
      setConfigs(configResult);
    } catch (error) {
      notify(error instanceof Error ? error.message : "管理数据加载失败", "error");
    }
  }, [notify]);
  useEffect(() => { load(); }, [load]);

  const toggleUser = async (item: AdminUser) => {
    try {
      await api(`/api/admin/users/${item.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: item.status ? 0 : 1 }),
      });
      notify(`账号已${item.status ? "停用" : "启用"}`);
      load();
    } catch (error) {
      notify(error instanceof Error ? error.message : "操作失败", "error");
    }
  };

  return (
    <div className="admin-page">
      <div className="admin-tabs">
        {[["users", "账号管理", UserRound], ["stores", "组织架构", Building2], ["config", "系统设置", Settings]].map(([value, label, Icon]) => {
          const TabIcon = Icon as typeof UserRound;
          return <button key={value as string} className={tab === value ? "active" : ""} onClick={() => setTab(value as string)}><TabIcon size={17} />{label as string}</button>;
        })}
      </div>

      {tab === "users" && (
        <section className="panel admin-table-panel">
          <div className="table-toolbar"><div><h2>系统账号</h2><span>共 {users.length} 个账号 · 7 级权限体系</span></div><button className="primary-button" onClick={() => setShowCreate(true)}><UserPlus size={17} />添加账号</button></div>
          <div className="admin-table">
            <div className="admin-table-head"><span>用户</span><span>角色</span><span>所属组织</span><span>状态</span><span>创建时间</span><span /></div>
            {users.map((item) => (
              <div className="admin-table-row" key={item.id}>
                <span className="customer-cell"><i>{item.nickname.slice(0, 1)}</i><span><strong>{item.nickname}</strong><small>@{item.username}</small></span></span>
                <span><i className="role-level">L{item.role_level}</i>{item.role_name}</span>
                <span><strong>{item.store_name || "全局"}</strong><small>{item.team_name}</small></span>
                <span><StatusBadge status={item.status ? "已启用" : "已停用"} /></span>
                <span>{shortDate(item.created_at)}</span>
                <span><button className="row-action" onClick={() => toggleUser(item)}>{item.status ? "停用" : "启用"}</button></span>
              </div>
            ))}
          </div>
        </section>
      )}

      {tab === "stores" && (
        <div className="organization-admin">
          <section className="panel team-management">
            <PanelHeader title="团队管理" subtitle="修改后，小团队长及以上账号左侧会显示新的团队名称" />
            <div className="team-admin-list">
              {teams.map((team) => (
                <div key={team.id}>
                  <span className="team-admin-icon"><UsersRound size={19} /></span>
                  <div>
                    <strong>{team.name}</strong>
                    <small>{team.shareholder_name} · {team.store_count} 家门店 · {team.user_count} 名成员</small>
                  </div>
                  <button className="ghost-button" onClick={() => setEditingTeam({ id: team.id, name: team.name })}>
                    编辑名称
                  </button>
                </div>
              ))}
            </div>
          </section>
          <div className="section-heading-row organization-store-heading">
            <div><h2>门店列表</h2><span>查看团队下属门店</span></div>
          </div>
          <div className="store-grid">
            {stores.map((store) => (
              <article className="panel store-card" key={String(store.id)}>
                <div className="store-card-icon"><Store size={21} /></div>
                <StatusBadge status={store.status ? "营业中" : "停业"} />
                <h3>{store.name}</h3>
                <p>{store.address}</p>
                <div><span>所属团队<strong>{store.team_name}</strong></span><span>成员数<strong>{store.user_count} 人</strong></span></div>
              </article>
            ))}
          </div>
        </div>
      )}

      {tab === "config" && (
        <section className="panel config-panel">
          <PanelHeader title="系统运行参数" subtitle="本地 1.0 使用安全的模拟服务配置" />
          {configs.map((config) => (
            <div className="config-row" key={config.config_key}>
              <span className="config-icon"><Settings size={18} /></span>
              <div><strong>{config.description}</strong><small>{config.config_key}</small></div>
              <code>{config.config_value}</code>
            </div>
          ))}
        </section>
      )}

      {showCreate && (
        <AdminUserModal
          stores={stores}
          onClose={() => setShowCreate(false)}
          onCreated={() => {
            setShowCreate(false);
            notify("新账号已创建，默认密码为 123456");
            load();
          }}
          notify={notify}
        />
      )}
      {editingTeam && (
        <TeamEditModal
          team={editingTeam}
          onClose={() => setEditingTeam(null)}
          onSaved={() => {
            setEditingTeam(null);
            notify("团队名称已更新，刷新或重新登录后左侧名称将同步");
            load();
          }}
          notify={notify}
        />
      )}
    </div>
  );
}

function TeamEditModal({
  team,
  onClose,
  onSaved,
  notify,
}: {
  team: { id: number; name: string };
  onClose: () => void;
  onSaved: () => void;
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [name, setName] = useState(team.name);
  const [saving, setSaving] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await api(`/api/admin/teams/${team.id}`, {
        method: "PATCH",
        body: JSON.stringify({ name }),
      });
      onSaved();
    } catch (error) {
      notify(error instanceof Error ? error.message : "团队名称修改失败", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal title="修改团队名称" subtitle="此名称将展示给小团队长及以上角色" onClose={onClose}>
      <form className="modal-form" onSubmit={submit}>
        <FormField label="团队名称" required>
          <input
            required
            minLength={2}
            maxLength={128}
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="请输入团队名称"
          />
        </FormField>
        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose}>取消</button>
          <button className="primary-button" disabled={saving}>
            {saving ? <LoaderCircle className="spin" size={17} /> : <Check size={17} />}
            保存名称
          </button>
        </div>
      </form>
    </Modal>
  );
}

function AdminUserModal({
  stores,
  onClose,
  onCreated,
  notify,
}: {
  stores: Array<Record<string, string | number>>;
  onClose: () => void;
  onCreated: () => void;
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [form, setForm] = useState({ username: "", nickname: "", role_level: "1", store_id: "1" });
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    try {
      await api("/api/admin/users", { method: "POST", body: JSON.stringify({ ...form, role_level: Number(form.role_level), store_id: Number(form.store_id), team_id: 1 }) });
      onCreated();
    } catch (error) {
      notify(error instanceof Error ? error.message : "账号创建失败", "error");
    }
  };
  return (
    <Modal title="添加系统账号" subtitle="创建后可在列表中调整状态" onClose={onClose}>
      <form className="modal-form" onSubmit={submit}>
        <FormField label="登录账号" required><input required value={form.username} onChange={(event) => setForm({ ...form, username: event.target.value })} placeholder="如：emp008" /></FormField>
        <FormField label="用户姓名" required><input required value={form.nickname} onChange={(event) => setForm({ ...form, nickname: event.target.value })} placeholder="请输入姓名" /></FormField>
        <FormField label="权限角色"><select value={form.role_level} onChange={(event) => setForm({ ...form, role_level: event.target.value })}>{Object.entries({ 1: "员工", 2: "店长", 3: "小团队长", 4: "团队长", 5: "股东", 6: "老大", 7: "管理员" }).map(([level, label]) => <option value={level} key={level}>L{level} · {label}</option>)}</select></FormField>
        <FormField label="绑定门店"><select value={form.store_id} onChange={(event) => setForm({ ...form, store_id: event.target.value })}>{stores.map((store) => <option value={store.id} key={String(store.id)}>{store.name}</option>)}</select></FormField>
        <div className="info-note"><CircleAlert size={16} />初始密码为 123456，请在真实部署前接入企业账号体系。</div>
        <div className="modal-actions"><button type="button" className="ghost-button" onClick={onClose}>取消</button><button className="primary-button">创建账号</button></div>
      </form>
    </Modal>
  );
}

function ProfilePage({
  user,
  notify,
}: {
  user: User;
  notify: (message: string, kind?: Toast["kind"]) => void;
}) {
  const [style, setStyle] = useState(user.communication_style);
  return (
    <div className="profile-page">
      <section className="profile-hero panel">
        <div className="large-profile-avatar">{user.nickname.slice(0, 1)}</div>
        <div><span>{user.role_name}</span><h2>{user.nickname}</h2><p>@{user.username} · {user.store_name}</p></div>
        <i className="role-seal">L{user.role_level}</i>
      </section>
      <div className="profile-grid">
        <section className="panel profile-settings">
          <PanelHeader title="沟通风格" subtitle="AI 生成客户话术时会参考此设置" />
          <div className="style-options">
            {["亲切自然", "专业耐心", "朋友式沟通", "简洁有力"].map((option) => (
              <button className={style === option ? "active" : ""} key={option} onClick={() => setStyle(option)}><MessageSquareText size={18} /><strong>{option}</strong><span>{style === option && <Check size={14} />}</span></button>
            ))}
          </div>
          <button className="primary-button" onClick={() => notify("沟通风格已保存到当前设备")}>保存偏好</button>
        </section>
        <section className="panel organization-card">
          <PanelHeader title="组织信息" subtitle="你的数据可见范围" />
          <div className="organization-list">
            <div><span><Store size={18} /></span><p>所属门店<strong>{user.store_name}</strong></p></div>
            <div><span><UsersRound size={18} /></span><p>所属团队<strong>{user.team_name}</strong></p></div>
            <div><span><Target size={18} /></span><p>权限等级<strong>L{user.role_level} · {user.role_name}</strong></p></div>
          </div>
        </section>
      </div>
    </div>
  );
}

function Modal({
  title,
  subtitle,
  onClose,
  children,
  wide = false,
}: {
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
  wide?: boolean;
}) {
  return (
    <div className="modal-layer">
      <button className="modal-backdrop" onClick={onClose} aria-label="关闭弹窗" />
      <div className={`modal ${wide ? "modal-wide" : ""}`}>
        <header><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div><button className="icon-button" onClick={onClose}><X size={20} /></button></header>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
}

function FormField({
  label,
  required,
  full,
  children,
}: {
  label: string;
  required?: boolean;
  full?: boolean;
  children: ReactNode;
}) {
  return <label className={full ? "form-field full" : "form-field"}><span>{label}{required && <i>*</i>}</span>{children}</label>;
}

function PanelHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return <div className="panel-header"><div><h3>{title}</h3>{subtitle && <span>{subtitle}</span>}</div>{action}</div>;
}

function SegmentedControl({
  value,
  onChange,
  options,
}: {
  value: string;
  onChange: (value: string) => void;
  options: Array<{ value: string; label: string }>;
}) {
  return (
    <div className="segmented-control">
      {options.map((option) => <button key={option.value} className={value === option.value ? "active" : ""} onClick={() => onChange(option.value)}>{option.label}</button>)}
    </div>
  );
}

function StatusBadge({ status }: { status: string | number }) {
  const value = String(status);
  const tone = ["已成交", "已完成", "已接受", "营业中", "已启用", "执行中"].includes(value)
    ? "success"
    : ["重点客户", "待确认", "未成交", "待回访"].includes(value)
      ? "warning"
      : value === "已停用" || value === "停业"
        ? "muted"
        : "neutral";
  return <span className={`status-badge ${tone}`}><i />{value}</span>;
}

function PageLoader({ label, compact = false }: { label: string; compact?: boolean }) {
  return <div className={compact ? "page-loader compact" : "page-loader"}><LoaderCircle className="spin" size={23} /><span>{label}</span></div>;
}

function EmptyState({ title, description }: { title: string; description: string }) {
  return <div className="empty-state"><span><FileText size={23} /></span><h3>{title}</h3><p>{description}</p></div>;
}
