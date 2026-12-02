"use client";

import { Button, ConfigProvider, Drawer, Layout, Menu, Popover, Segmented, Typography, theme } from "antd";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";

import { ChatProvider, useChat } from "@/components/ChatProvider";
import { ChatIcon, DocumentIcon, LogoIcon, MenuIcon, PlusIcon, SettingsIcon, StatusIcon } from "@/components/Icons";
import { setThemePreference, useThemePreference } from "@/hooks/useThemePreference";
import { getThemeConfig, THEME_OPTIONS } from "@/theme/themeConfig";

const NAV_ITEMS = [
  { key: "/", icon: <ChatIcon />, label: <Link href="/">Chat</Link> },
  { key: "/documents", icon: <DocumentIcon />, label: <Link href="/documents">Documents</Link> },
  { key: "/status", icon: <StatusIcon />, label: <Link href="/status">Status</Link> },
];

function Brand() {
  return (
    <Link href="/" className="brand">
      <span className="brand-logo">
        <LogoIcon size={20} />
      </span>
      <span>
        <span className="brand-name">TrustDoc AI</span>
        <span className="brand-tagline">Version-aware trust documents</span>
      </span>
    </Link>
  );
}

function ThemeSettings({ preference }) {
  const content = (
    <div className="settings-popover">
      <Typography.Text type="secondary" className="small-note">
        Appearance
      </Typography.Text>
      <Segmented block value={preference} onChange={setThemePreference} options={THEME_OPTIONS} />
    </div>
  );
  return (
    <Popover content={content} trigger="click" placement="topLeft">
      <Button type="text" block icon={<SettingsIcon />} className="sider-button">
        Settings
      </Button>
    </Popover>
  );
}

function SidebarContent({ preference, onNavigate }) {
  const pathname = usePathname();
  const router = useRouter();
  const { newChat, busy } = useChat();

  function handleNewChat() {
    newChat();
    router.push("/");
    onNavigate?.();
  }

  return (
    <div className="sider-content">
      <Brand />
      <Button block icon={<PlusIcon />} onClick={handleNewChat} disabled={busy} className="new-chat-button">
        New chat
      </Button>
      <Menu
        mode="inline"
        selectedKeys={[pathname]}
        items={NAV_ITEMS}
        onClick={() => onNavigate?.()}
        className="sider-menu"
      />
      <div className="sider-footer">
        <ThemeSettings preference={preference} />
        <Typography.Text type="secondary" className="small-note">
          Informational assistant, not legal advice. Runs on a local model.
        </Typography.Text>
      </div>
    </div>
  );
}

function Shell({ preference, isDark, children }) {
  const { token } = theme.useToken();
  const [drawerOpen, setDrawerOpen] = useState(false);

  // Expose the active theme's colours to the plain CSS in globals.css on :root, so custom
  // elements (including those inside drawers and popovers, which antd renders outside the
  // shell) switch between light and dark together with the antd components.
  const cssVariables = `:root {
    --td-border: ${token.colorBorderSecondary};
    --td-fill: ${token.colorFillTertiary};
    --td-fill-strong: ${token.colorFillSecondary};
    --td-surface: ${token.colorBgContainer};
    --td-elevated: ${token.colorBgElevated};
    --td-text: ${token.colorText};
    --td-text-secondary: ${token.colorTextSecondary};
    --td-primary: ${token.colorPrimary};
    --td-primary-bg: ${token.colorPrimaryBg};
    --td-shadow: ${token.boxShadowSecondary};
    color-scheme: ${isDark ? "dark" : "light"};
  }`;

  return (
    <Layout className="app-shell">
      <style>{cssVariables}</style>
      <Layout.Sider width={260} className="app-sider">
        <SidebarContent preference={preference} />
      </Layout.Sider>
      <Drawer
        placement="left"
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        size={280}
        closable={false}
        styles={{ body: { padding: 0 } }}
      >
        <SidebarContent preference={preference} onNavigate={() => setDrawerOpen(false)} />
      </Drawer>
      <Layout className="app-main">
        <header className="mobile-header">
          <Button type="text" icon={<MenuIcon />} onClick={() => setDrawerOpen(true)} aria-label="Open menu" />
          <Brand />
        </header>
        <Layout.Content className="app-content">{children}</Layout.Content>
      </Layout>
    </Layout>
  );
}

export default function AppShell({ children }) {
  const { preference, isDark } = useThemePreference();
  return (
    <ConfigProvider theme={getThemeConfig(isDark)}>
      <ChatProvider>
        <Shell preference={preference} isDark={isDark}>{children}</Shell>
      </ChatProvider>
    </ConfigProvider>
  );
}
