local selection = ya.sync(function()
    local paths = {}
    for _, file in pairs(cx.active.selected) do
        paths[#paths + 1] = tostring(file.url)
    end
    table.sort(paths)
    return cx.active.current.cwd, paths
end)

local function warn(message)
    ya.notify { title = "Edit selection", content = tostring(message), level = "warn", timeout = 5 }
end

local function edit(list, cwd)
    local tmp, err = Command("mktemp"):output()
    if not tmp or not tmp.status.success then return nil, err or "Cannot create the selection list" end
    local path = tmp.stdout:gsub("\n$", "")
    local ok, problem = fs.write(Url(path), list)
    local result
    if ok then
        local permit = ui.hide()
        local status
        status, problem = Command("nvim")
            :arg({ "-n", "--cmd", "set nomodeline", "-c", "setlocal number norelativenumber", "--", path })
            :cwd(tostring(cwd)):stdin(Command.INHERIT):stdout(Command.INHERIT):stderr(Command.INHERIT):status()
        permit:drop()
        if status and status.success then
            result, problem = Command("cat"):arg(path):output()
        end
    end
    fs.remove("file", Url(path))
    if result and result.status.success then return result.stdout or "" end
    return nil, problem
end

return {
    entry = function()
        local cwd, paths = selection()
        for _, path in ipairs(paths) do
            if path:find("\n", 1, true) then return warn("Cannot edit a path containing a newline") end
        end
        local list = #paths > 0 and table.concat(paths, "\n") .. "\n" or ""
        local edited, err = edit(list, cwd)
        if err then return warn(err) end
        if not edited or edited == list then return end

        local files = { state = "on" }
        for line in edited:gmatch("[^\n]+") do
            local url = Url(line)
            if not url.is_absolute then url = cwd:join(line) end
            local file, problem = fs.file(url)
            if not file then return warn(line .. " — " .. tostring(problem)) end
            files[#files + 1] = file
        end
        ya.emit("escape", { select = true })
        if #files > 0 then ya.emit("toggle_all", files) end
    end,
}
