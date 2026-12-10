pcall(function() client.speedmode(800) end)
local dir="Y:/"
local pos=0
local hold={} local holdn=0 local waitn=0
local TH={} local TID=nil
local function rd() local f=io.open(dir.."cmd.txt","r") if not f then return nil end local t=f:read("*a") f:close() local L={} for l in t:gmatch("[^\n]+") do L[#L+1]=l end return L end
function log(s) local f=io.open(dir.."log.txt","a") f:write(s.."\n") f:close() end
function dumpd(fn,dom) local f=io.open(dir..fn,"wb") local n=memory.getmemorydomainsize(dom) local t={} for i=0,n-1 do t[#t+1]=string.char(memory.readbyte(i,dom)) end f:write(table.concat(t)) f:close() end
while true do
  if holdn>0 then joypad.set(hold) holdn=holdn-1
  elseif waitn>0 then waitn=waitn-1
  else
    local L=rd()
    if L and #L>pos then
      pos=pos+1 local c=L[pos]
      local a,b,cc=c:match("^(%S+)%s*(%S*)%s*(.*)")
      if a=="p" then hold={} for k in b:gmatch("[^+]+") do hold["P1 "..k]=true end holdn=tonumber(cc) or 4
      elseif a=="w" then waitn=tonumber(b)
      elseif a=="shot" then client.screenshot(dir..b)
      elseif a=="save" then savestate.save(dir..b)
      elseif a=="load" then savestate.load(dir..b)
      elseif a=="dump" then dumpd(b,cc)
      elseif a=="lua" then local fn=load(c:sub(5)) local ok,e=pcall(fn) if not ok then log("ERR "..tostring(e)) end
      elseif a=="exit" then client.exit() end
      log("done "..pos.." "..c)
    end
  end
  emu.frameadvance()
end
