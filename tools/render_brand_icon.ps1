$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$assetDirectory = Join-Path (Split-Path $PSScriptRoot -Parent) 'assets'

function New-BrandPng([int]$Size) {
    $bitmap = [System.Drawing.Bitmap]::new($Size, $Size)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.ScaleTransform($Size / 128.0, $Size / 128.0)
    $tile = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $tile.AddArc(4,4,52,52,180,90)
    $tile.AddArc(72,4,52,52,270,90)
    $tile.AddArc(72,72,52,52,0,90)
    $tile.AddArc(4,72,52,52,90,90)
    $tile.CloseFigure()
    $brush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#142D48'))
    $graphics.FillPath($brush, $tile)
    $brush.Dispose()
    $tile.Dispose()

    function Draw-BrandPath($Path, [string]$Color, [float]$Width) {
        $pen = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml($Color), $Width)
        $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
        $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
        $pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
        $graphics.DrawPath($pen, $Path)
        $pen.Dispose()
        $Path.Dispose()
    }
    $back = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $back.AddLine(31,45,31,91)
    $back.AddBezier(31,91,31,96,33,98,38,98)
    $back.AddLine(38,98,75,98)
    Draw-BrandPath $back '#60A5FA' 6
    $front = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $front.AddLine(49,28,79,28)
    $front.AddLine(79,28,97,46)
    $front.AddLine(97,46,97,77)
    $front.AddBezier(97,77,97,82,95,84,90,84)
    $front.AddLine(90,84,49,84)
    $front.AddBezier(49,84,45,84,43,82,43,78)
    $front.AddLine(43,78,43,34)
    $front.AddBezier(43,34,43,30,45,28,49,28)
    $front.CloseFigure()
    Draw-BrandPath $front '#FFFFFF' 6
    $fold = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $fold.AddLines([System.Drawing.PointF[]]@([System.Drawing.PointF]::new(79,29),[System.Drawing.PointF]::new(79,46),[System.Drawing.PointF]::new(96,46)))
    Draw-BrandPath $fold '#60A5FA' 5
    $check = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $check.AddLines([System.Drawing.PointF[]]@([System.Drawing.PointF]::new(55,63),[System.Drawing.PointF]::new(65,72),[System.Drawing.PointF]::new(83,54)))
    Draw-BrandPath $check '#43D9BC' 6
    $graphics.Dispose()
    $stream = [System.IO.MemoryStream]::new()
    $bitmap.Save($stream, [System.Drawing.Imaging.ImageFormat]::Png)
    $bitmap.Dispose()
    $bytes = $stream.ToArray()
    $stream.Dispose()
    return ,$bytes
}

$sizes = @(16,24,32,48,64,128,256)
$frames = @{}
foreach ($size in $sizes) { $frames[$size] = New-BrandPng $size }
[System.IO.File]::WriteAllBytes((Join-Path $assetDirectory 'survey-mark-48.png'), $frames[48])
[System.IO.File]::WriteAllBytes((Join-Path $assetDirectory 'survey-mark.png'), (New-BrandPng 512))
$file = [System.IO.File]::Create((Join-Path $assetDirectory 'app.ico'))
$writer = [System.IO.BinaryWriter]::new($file)
$writer.Write([uint16]0)
$writer.Write([uint16]1)
$writer.Write([uint16]$sizes.Count)
$offset = 6 + 16 * $sizes.Count
foreach ($size in $sizes) {
    $dimension = if ($size -eq 256) { 0 } else { $size }
    $writer.Write([byte]$dimension)
    $writer.Write([byte]$dimension)
    $writer.Write([byte]0)
    $writer.Write([byte]0)
    $writer.Write([uint16]1)
    $writer.Write([uint16]32)
    $writer.Write([uint32]$frames[$size].Length)
    $writer.Write([uint32]$offset)
    $offset += $frames[$size].Length
}
foreach ($size in $sizes) { $writer.Write([byte[]]$frames[$size]) }
$writer.Dispose()
