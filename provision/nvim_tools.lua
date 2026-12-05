-- Packages used by the enabled LSP, formatter, and linter configs.
local tools = {
    "bash-language-server",
    "css-lsp",
    "eslint_d",
    "gofumpt",
    "golines",
    "gopls",
    "html-lsp",
    "json-lsp",
    "lua-language-server",
    "prettierd",
    "pyproject-fmt",
    "pyrefly",
    "ruff",
    "shellcheck",
    "shfmt",
    "stylua",
    "tinymist",
    "typstyle",
    "vtsls",
    "yaml-language-server",
    "yamlfmt",
}

local registry = require("mason-registry")
local missing = vim.tbl_filter(function(name) return not registry.is_installed(name) end, tools)
if #missing > 0 then vim.cmd.MasonInstall(missing) end
