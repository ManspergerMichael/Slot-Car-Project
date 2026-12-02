<#
.SYNOPSIS
Relays receiver USB serial traffic to the browser dashboard over localhost.

.DESCRIPTION
Use this bridge when the browser cannot access the receiver's serial port.
It serves the dashboard at /, streams serial lines as server-sent events at
/stream, and accepts dashboard commands at /send. The X-MSR header is required
for /send requests. Closing this PowerShell process stops the bridge.

.PARAMETER Port
Receiver COM port. If omitted, the last enumerated Windows serial port is used.

.PARAMETER HttpPort
Local HTTP port used by the dashboard bridge (default 8766).

.PARAMETER Page
Dashboard HTML file to serve; defaults to MSR_Car_Dashboard.html beside this script.

.EXAMPLE
Start_Bridge.bat COM4
#>
param([string]$Port = "", [int]$HttpPort = 8766, [string]$Page = "")
if ($Page -eq "") { $Page = Join-Path $PSScriptRoot "MSR_Car_Dashboard.html" }

# Discover a receiver port unless the caller supplied one.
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
    # Write UTF-8 response/event text and flush it immediately to the browser.
    $b = $enc.GetBytes($text)
    $res.OutputStream.Write($b, 0, $b.Length)
    $res.OutputStream.Flush()
}

try {
    while ($true) {
        # Handle one pending HTTP request without blocking serial input.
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
        # Buffer serial bytes until newline-delimited records can be sent as SSE.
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
