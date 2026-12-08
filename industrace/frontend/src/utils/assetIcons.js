const assetTypeIcons = [
  [/pump|compressor/, 'pi-refresh'],
  [/conveyor/, 'pi-arrows-h'],
  [/drive|relay|ied/, 'pi-bolt'],
  [/hmi|workstation/, 'pi-desktop'],
  [/sensor|transmitter|meter/, 'pi-chart-bar'],
  [/plc|rtu|controller/, 'pi-cog'],
  [/switch|router|firewall|network|gateway/, 'pi-sitemap'],
  [/server|historian|scada/, 'pi-server']
]

export function getAssetIcon(asset) {
  const { icon, name } = asset?.asset_type || {}
  if (icon === 'pi-gauge') return 'pi-sliders-h'
  if (/^pi-[a-z0-9-]+$/.test(icon || '')) return icon
  return assetTypeIcons.find(([pattern]) => pattern.test(name?.toLowerCase() || ''))?.[1] || 'pi-box'
}
