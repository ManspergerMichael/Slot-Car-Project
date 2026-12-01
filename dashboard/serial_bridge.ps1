# serial_bridge.ps1 - pass the receiver's USB serial lines to the dashboard over http://localhost:8766
# Use it when the browser's serial port list is empty. No installs: it uses Windows' own .NET serial port.
#   GET /stream         server-sent events, one "data:" line per serial line
#   GET /               the dashboard page
#   GET /send?c=...     one command for the receiver; needs the X-MSR header, so other web pages can't send any
# Start it with Start_Bridge.bat, then press "Connect via bridge" in the dashboard. Close this window to stop.
param([string]$Port = "", [int]$HttpPort = 8766, [string]$Page = "")
if ($Page -eq "") { $Page = Join-Path $PSScriptRoot "MSR_Car_Dashboard.html" }

if ($Port -eq "") {
    $ports = [System.IO.Ports.SerialPort]::GetPortNames()
    if ($ports.Count -eq 0) { Write-Host "No COM port found. Plug in the receiver and try again."; Read-Host "Press Enter to close"; exit 1 }
    $Port = $ports[-1]
}
Write-Host "Serial bridge: $Port -> http://localhost:$HttpPort/stream   (close this window to stop)"

$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, "None", 8, "One"
$sp.DtrEnable = $false; $sp.RtsEnable = $false; $sp.ReadTimeout = 50
try { $sp.Open() } catch { Write-Host "Can't open $Port. Close the dashboard tab or any program using it."; Read-Host "Press Enter to close"; exit 1 }

$http = New-Object System.Net.HttpListener
$http.Prefixes.Add("http://localhost:$HttpPort/")
$http.Start()
$enc = [System.Text.Encoding]::UTF8
$buf = ""
$stream = $null
$lastBeat = Get-Date
Start-Process "http://localhost:$HttpPort/"
$pending = $http.BeginGetContext($null, $null)

function Send-Text($res, [string]$text) {
    $b = $enc.GetBytes($text)
    $res.OutputStream.Write($b, 0, $b.Length)
    $res.OutputStream.Flush()
}

try {
    while ($true) {
        # handle any new HTTP request without blocking the serial stream
        if ($pending.IsCompleted) {
            $ctx = $http.EndGetContext($pending)
            $pending = $http.BeginGetContext($null, $null)
            $res = $ctx.Response
            $path = $ctx.Request.Url.AbsolutePath
            if ($path -eq "/") {
                try { $b = [System.IO.File]::ReadAllBytes($Page); $res.ContentType = "text/html; charset=utf-8"; $res.Headers.Add("Cache-Control", "no-store"); $res.OutputStream.Write($b, 0, $b.Length); $res.Close() } catch {}
            } elseif ($path -eq "/stream") {
                if ($stream -ne $null) { try { $stream.Close() } catch {} }
                $res.ContentType = "text/event-stream"
                $res.Headers.Add("Cache-Control", "no-cache")
                $res.SendChunked = $true
                try { Send-Text $res "data: BRIDGE:$Port`n`n"; $stream = $res; Write-Host "Dashboard connected" } catch { $stream = $null }
            } elseif ($path -eq "/send") {
                $c = $ctx.Request.QueryString["c"]
                if (($ctx.Request.Headers["X-MSR"] -eq "1") -and ($c -cmatch '^(STOP|AUTO|LIMP|TRAIN|LEARN|RACE|K|LZ|(T|LP|AM|LB|LC):[0-9.]{1,6}|LS:[0-7]:(100|[1-9]?[0-9])|U:[A-Za-z0-9+/=]{4,220})$')) { $sp.Write($c + "`n"); $msg = "ok" } else { $msg = "bad command"; $res.StatusCode = 400 }
                try { Send-Text $res $msg; $res.Close() } catch {}
            } else {
                try { Send-Text $res "MSR serial bridge on $Port. The dashboard reads /stream."; $res.Close() } catch {}
            }
        }
        # pass serial lines to the dashboard
        $buf += $sp.ReadExisting()
        $out = ""
        while (($i = $buf.IndexOf("`n")) -ge 0) {
            $line = $buf.Substring(0, $i).TrimEnd("`r")
            $buf = $buf.Substring($i + 1)
            if ($line.Length -gt 0) { $out += "data: $line`n`n" }
        }
        if ($buf.Length -gt 20000) { $buf = "" }
        if ($stream -ne $null) {
            if ($out -eq "" -and ((Get-Date) - $lastBeat).TotalSeconds -gt 5) { $out = ": keep-alive`n`n" }
            if ($out -ne "") {
                try { Send-Text $stream $out; $lastBeat = Get-Date }
                catch { Write-Host "Dashboard disconnected"; try { $stream.Close() } catch {}; $stream = $null }
            }
        }
        Start-Sleep -Milliseconds 15
    }
} finally {
    try { $http.Stop() } catch {}
    $sp.Close()
}
