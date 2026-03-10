<template>
  <div class="hemicycle-wrapper">
    <div ref="container" class="hemicycle-container"></div>
    <div id="tooltip" class="tooltip hidden"></div>
  </div>
</template>

<script>
export default {
  name: "Hemicycle",

  props: {
    data: { type: Array, required: true },
    scaleDomain: { type: Array, default: () => [0, 100] },
    scaleRange: { type: Array, default: () => [4, 16] },
    minInnerRadiusFactor: { type: Number, default: 0.3 },
    gap: { type: Number, default: 1 },
    colorInterpolation: { type: String, default: "interpolateRdBu" },
    noPositionColor: { type: String, default: "#888" },
    sizeLegend: { type: Array, default: () => [] },
    colorLegend: { type: Array, default: () => [] }
  },

  data() {
    return {
      tooltipPinned: false,
      currentView: "rectangular"
    }
  },

  mounted() {
    this.loadD3(() => this.draw(this.data))
    document.addEventListener("click", this.handleOutsideClick)
  },

  beforeUnmount() {
    document.removeEventListener("click", this.handleOutsideClick)
  },

  watch: {
    data(newData) {
      if (window.d3) this.draw(newData)
    },
    sizeLegend() {
      if (window.d3 && this.data) this.draw(this.data)
    },
    colorLegend() {
      if (window.d3 && this.data) this.draw(this.data)
    }
  },

  methods: {
    //------------------------------------------------------------------
    // Tooltip
    //------------------------------------------------------------------
    showTooltip(event, d) {
      const tooltip = window.d3.select("#tooltip")

      const content = `
        <a href="${d.url || '#'}" class="tooltip-link" target="_blank">
          ${d.tooltip}
        </a>
      `

      tooltip
        .classed("hidden", false)
        .html(content)

      this.moveTooltip(event)
    },

    moveTooltip(event) {
      const tooltip = window.d3.select("#tooltip")
      const tooltipNode = document.getElementById("tooltip")

      const clientX =
        event.clientX ??
        event.touches?.[0]?.clientX ??
        event.changedTouches?.[0]?.clientX

      const clientY =
        event.clientY ??
        event.touches?.[0]?.clientY ??
        event.changedTouches?.[0]?.clientY

      if (clientX == null || clientY == null) return

      const tooltipWidth = tooltipNode.offsetWidth || 120
      const screenWidth = window.innerWidth
      const isRightSide = clientX > screenWidth / 2
      const offsetX = isRightSide ? -tooltipWidth - 12 : 12

      tooltip
        .style("left", clientX + offsetX + "px")
        .style("top", clientY - 20 + "px")
    },

    hideTooltip() {
      window.d3.select("#tooltip").classed("hidden", true)
    },

    handleOutsideClick(event) {
      const tooltip = document.getElementById("tooltip")
      if (tooltip && tooltip.contains(event.target)) return

      this.tooltipPinned = false
      this.hideTooltip()
    },

    setViewMode(viewMode) {
      if (this.currentView === viewMode) return
      this.currentView = viewMode
      if (window.d3 && this.data) this.draw(this.data)
    },

    //------------------------------------------------------------------
    // Utils
    //------------------------------------------------------------------
    isna(number) {
      return number === null || isNaN(number)
    },

    hexToLuminance(hex) {
      if (!hex || typeof hex !== "string") return 0.5

      let r
      let g
      let b
      const m6 = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex)
      const m3 = /^#?([a-f\d])([a-f\d])([a-f\d])$/i.exec(hex)

      if (m6) {
        r = parseInt(m6[1], 16) / 255
        g = parseInt(m6[2], 16) / 255
        b = parseInt(m6[3], 16) / 255
      } else if (m3) {
        r = parseInt(m3[1] + m3[1], 16) / 255
        g = parseInt(m3[2] + m3[2], 16) / 255
        b = parseInt(m3[3] + m3[3], 16) / 255
      } else {
        return 0.5
      }

      return 0.2126 * r + 0.7152 * g + 0.0722 * b
    },

    buildNodes(data, buildTarget, scoreToR) {
      return data.map((d, i) => {
        const target = buildTarget(d)
        return {
          id: i,
          ...d,
          r: scoreToR(d.score),
          x: target.x,
          y: target.y,
          tx: target.x,
          ty: target.y,
          hasPos: target.hasPos
        }
      })
    },

    drawNodes(svg, nodes) {
      const d3 = window.d3

      return svg
        .selectAll("circle.node")
        .data(nodes)
        .enter()
        .append("circle")
        .attr("class", "node")
        .attr("r", d => d.r)
        .attr("fill", d => d.color)
        .attr("stroke", "#333")
        .attr("stroke-width", 0.5)
        .attr("opacity", 0.85)
        .style("cursor", "pointer")
        .style("transition", "opacity 0.15s")
        .on("mouseover", (event, d) => {
          d3.select(event.currentTarget)
            .attr("opacity", 1)
            .attr("stroke-width", 1.5)
          if (this.tooltipPinned) return
          this.showTooltip(event, d)
        })
        .on("mousemove", event => {
          if (!this.tooltipPinned) this.moveTooltip(event)
        })
        .on("mouseout", event => {
          d3.select(event.currentTarget)
            .attr("opacity", 0.85)
            .attr("stroke-width", 0.5)
          if (!this.tooltipPinned) this.hideTooltip()
        })
        .on("click", (event, d) => {
          event.stopPropagation()
          const isDesktop = window.matchMedia("(pointer: fine)").matches

          if (isDesktop) {
            if (d.url) window.open(d.url, "_blank")
            return
          }

          this.tooltipPinned = true
          this.showTooltip(event, d)
        })
    },

    simulateNodes(nodes, clampNodes, tickCount = 300) {
      const d3 = window.d3
      const simulation = d3
        .forceSimulation(nodes)
        .stop()
        .force("collide", d3.forceCollide().radius(d => d.r + this.gap))
        .force("x", d3.forceX(d => d.tx).strength(0.2))
        .force("y", d3.forceY(d => d.ty).strength(0.2))

      for (let i = 0; i < tickCount; i++) {
        simulation.tick()
        clampNodes()
      }
    },

    clampNodesToRect(nodes, bounds) {
      nodes.forEach(d => {
        d.x = Math.max(bounds.left + d.r, Math.min(bounds.right - d.r, d.x))
        d.y = Math.max(bounds.top + d.r, Math.min(bounds.bottom - d.r, d.y))
      })
    },

    clampNodesToHemicycle(nodes, cx, cy, outerRadius) {
      nodes.forEach(d => {
        const dx = d.x - cx
        const dy = cy - d.y
        let radius = Math.sqrt(dx * dx + dy * dy)
        let theta = Math.atan2(dx, dy)
        const maxRadius = (d.hasPos ? outerRadius : outerRadius * this.minInnerRadiusFactor) - d.r - this.gap

        radius = Math.min(radius, maxRadius)
        theta = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, theta))

        d.x = cx + Math.sin(theta) * radius
        d.y = cy - Math.cos(theta) * radius

        if (d.y > cy - d.r) d.y = cy - d.r
      })
    },

    drawCommonLegends(svg, width, scoreToR, layout = "hemicycle") {
      const colorLegendMetrics = this.drawColorLegend(svg, { x: 96, y: 24 })

      if (layout === "rectangular") {
        this.drawInlineSizeLegend(svg, scoreToR, {
          x: colorLegendMetrics.x + colorLegendMetrics.width + 18,
          y: colorLegendMetrics.y + colorLegendMetrics.badgeHeight + colorLegendMetrics.badgeGap / 2
        })
        return
      }

      this.drawSizeLegend(svg, width, scoreToR)
    },

    drawSvgToggle(svg) {
      const buttons = [
        {
          view: "rectangular",
          href: "/static/img/view-rectangular.svg",
          alt: "Vue rectangulaire"
        },
        {
          view: "hemicycle",
          href: "/static/img/view-hemicycle.svg",
          alt: "Vue hemicycle"
        }
      ]
      const x = 20
      const y = 24
      const size = 36
      const gap = 8
      const iconSize = 30

      const toggle = svg
        .append("g")
        .attr("class", "view-toggle-svg")
        .attr("transform", `translate(${x}, ${y})`)

      buttons.forEach((button, index) => {
        const isActive = this.currentView === button.view
        const buttonGroup = toggle
          .append("g")
          .attr("transform", `translate(0, ${index * (size + gap)})`)
          .style("cursor", "pointer")
          .on("click", event => {
            event.stopPropagation()
            this.setViewMode(button.view)
          })

        buttonGroup
          .append("rect")
          .attr("width", size)
          .attr("height", size)
          .attr("rx", 2)
          .attr("ry", 2)
          .attr("fill", isActive ? "#e9f2ff" : "#ffffff")
          .attr("stroke", isActive ? "#8eb8f5" : "#ccd3dd")
          .attr("stroke-width", 1.2)

        buttonGroup
          .append("image")
          .attr("href", button.href)
          .attr("x", (size - iconSize) / 2)
          .attr("y", (size - iconSize) / 2)
          .attr("width", iconSize)
          .attr("height", iconSize)
          .attr("preserveAspectRatio", "xMidYMid meet")

        buttonGroup
          .append("title")
          .text(button.alt)
      })
    },

    drawSizeLegend(svg, width, scoreToR) {
      if (!this.sizeLegend || this.sizeLegend.length === 0) return

      const sorted = [...this.sizeLegend].sort((a, b) => (a.score || 0) - (b.score || 0))
      const gap = 6
      const radii = sorted.map(item => scoreToR(Number(item.score)))
      const maxR = Math.max(...radii)
      const legendRight = 130
      const circleCx = legendRight - maxR - 2
      const legendSize = svg
        .append("g")
        .attr("class", "legend-size")
        .attr("transform", `translate(${width - legendRight - 10}, 24)`)

      let yOffset = 0
      sorted.forEach((item, i) => {
        const r = radii[i]
        const y = yOffset + r
        yOffset += 2 * r + gap

        legendSize.append("text")
          .attr("x", circleCx - r - 6)
          .attr("y", y + 4)
          .attr("text-anchor", "end")
          .attr("font-size", "12px")
          .attr("fill", "#333")
          .attr("font-family", "sans-serif")
          .text(item.label || "")

        legendSize.append("circle")
          .attr("cx", circleCx)
          .attr("cy", y)
          .attr("r", r)
          .attr("fill", "#555")
          .attr("stroke", "#333")
          .attr("stroke-width", 0.5)
      })
    },

    drawInlineSizeLegend(svg, scoreToR, options = {}) {
      if (!this.sizeLegend || this.sizeLegend.length === 0) return

      const sorted = [...this.sizeLegend].sort((a, b) => (a.score || 0) - (b.score || 0))
      const legendSize = svg
        .append("g")
        .attr("class", "legend-size-inline")
        .attr("transform", `translate(${options.x || 0}, ${options.y || 0})`)

      let cursorX = 0
      const itemGap = 16
      const labelGap = 7
      const charWidthEstimate = 6.6

      sorted.forEach(item => {
        const r = scoreToR(Number(item.score))
        const label = item.label || ""

        legendSize.append("circle")
          .attr("cx", cursorX + r)
          .attr("cy", 0)
          .attr("r", r)
          .attr("fill", "#555")
          .attr("stroke", "#333")
          .attr("stroke-width", 0.5)

        legendSize.append("text")
          .attr("x", cursorX + 2 * r + labelGap)
          .attr("y", 4)
          .attr("font-size", "12px")
          .attr("fill", "#333")
          .attr("font-family", "sans-serif")
          .text(label)

        cursorX += 2 * r + labelGap + label.length * charWidthEstimate + itemGap
      })
    },

    drawColorLegend(svg, options = {}) {
      if (!this.colorLegend || this.colorLegend.length === 0) return

      const badgesPerRow = 5
      const badgeHeight = 20
      const badgePaddingH = 6
      const badgeGap = 4
      const fontSize = 11
      const charWidthEstimate = 6.2
      const legendColor = svg
        .append("g")
        .attr("class", "legend-color")
        .attr("transform", `translate(${options.x || 20}, ${options.y || 24})`)

      let x = 0
      let y = 0
      let maxWidth = 0

      this.colorLegend.forEach((item, index) => {
        if (index > 0 && index % badgesPerRow === 0) {
          x = 0
          y += badgeHeight + badgeGap
        }

        const label = item.label || ""
        const textWidth = label.length * charWidthEstimate
        const badgeWidth = textWidth + 2 * badgePaddingH
        const isDark = this.hexToLuminance(item.color || "#888") < 0.45
        const textColor = isDark ? "#fff" : "#111"

        legendColor.append("rect")
          .attr("x", x)
          .attr("y", y)
          .attr("width", badgeWidth)
          .attr("height", badgeHeight)
          .attr("rx", 3)
          .attr("ry", 3)
          .attr("fill", item.color || "#888")

        legendColor.append("text")
          .attr("x", x + badgePaddingH)
          .attr("y", y + badgeHeight / 2 + 4)
          .attr("font-size", `${fontSize}px`)
          .attr("fill", textColor)
          .attr("font-family", "sans-serif")
          .text(label)

        x += badgeWidth + badgeGap
        maxWidth = Math.max(maxWidth, x - badgeGap)
      })

      return {
        x: options.x || 20,
        y: options.y || 24,
        width: maxWidth,
        badgeHeight,
        badgeGap
      }
    },

    drawRectangularView(svg, data, width, height, scoreToR, minYear, maxYear) {
      const d3 = window.d3
      const plot = {
        top: 92,
        right: 70,
        bottom: 42,
        left: 80
      }
      plot.width = width - plot.left - plot.right
      plot.height = height - plot.top - plot.bottom

      const xScale = d3
        .scaleLinear()
        .domain([-1, 1])
        .range([plot.left, plot.left + plot.width])

      const yScale = d3
        .scaleLinear()
        .domain([minYear, maxYear])
        .range([plot.top + plot.height, plot.top])

      svg.append("rect")
        .attr("x", plot.left)
        .attr("y", plot.top)
        .attr("width", plot.width)
        .attr("height", plot.height)
        .attr("fill", "#f4f7fb")
        .attr("stroke", "#d8dde6")
        .attr("stroke-width", 1)

      const firstDecade = Math.ceil(minYear / 10) * 10
      for (let year = firstDecade; year <= maxYear; year += 10) {
        const y = yScale(year)

        svg.append("line")
          .attr("x1", plot.left)
          .attr("x2", plot.left + plot.width)
          .attr("y1", y)
          .attr("y2", y)
          .attr("stroke", "#d7dbe3")
          .attr("stroke-width", 0.8)
          .attr("stroke-dasharray", "4,4")

        svg.append("text")
          .attr("x", plot.left - 10)
          .attr("y", y + 4)
          .attr("text-anchor", "end")
          .attr("font-size", "11px")
          .attr("fill", "#666")
          .attr("font-family", "sans-serif")
          .text(year)
      }

      const xTicks = [
        { value: -1, label: "extrême gauche" },
        { value: -0.5, label: "gauche" },
        { value: 0, label: "centre" },
        { value: 0.5, label: "droite" },
        { value: 1, label: "extrême droite" }
      ]

      xTicks.forEach(tick => {
        const x = xScale(tick.value)

        svg.append("line")
          .attr("x1", x)
          .attr("x2", x)
          .attr("y1", plot.top)
          .attr("y2", plot.top + plot.height)
          .attr("stroke", "#eceff4")
          .attr("stroke-width", 0.8)

        svg.append("text")
          .attr("x", x)
          .attr("y", plot.top + plot.height + 22)
          .attr("text-anchor", "middle")
          .attr("font-size", "11px")
          .attr("fill", "#666")
          .attr("font-family", "sans-serif")
          .text(tick.label)
      })

      const nodes = this.buildNodes(
        data,
        d => {
          const hasPos = !this.isna(d.position)
          return {
            x: hasPos ? xScale(d.position) : xScale(0),
            y: yScale(d.date),
            hasPos
          }
        },
        scoreToR
      )

      const node = this.drawNodes(svg, nodes)

      this.simulateNodes(
        nodes,
        () => this.clampNodesToRect(nodes, {
          left: plot.left,
          right: plot.left + plot.width,
          top: plot.top,
          bottom: plot.top + plot.height
        })
      )

      node.attr("cx", d => d.x).attr("cy", d => d.y)
      this.drawCommonLegends(svg, width, scoreToR, "rectangular")
    },

    drawHemicycleView(svg, data, width, height, scoreToR, minYear, maxYear) {
      const d3 = window.d3
      const cx = width / 2
      const cy = height * 0.95
      const outerRadius = Math.min(width, height * 2) * 0.45

      const yearRadius = d3
        .scaleLinear()
        .domain([minYear, maxYear])
        .range([outerRadius * this.minInnerRadiusFactor, outerRadius])

      svg
        .append("path")
        .attr(
          "d",
          d3.arc()
            .innerRadius(outerRadius * this.minInnerRadiusFactor)
            .outerRadius(outerRadius)
            .startAngle(-Math.PI / 2)
            .endAngle(Math.PI / 2)
        )
        .attr("transform", `translate(${cx},${cy})`)
        .attr("fill", "#f4f7fb")

      const gridYears = []
      for (let y = minYear - (minYear % 5) + 5; y <= maxYear; y += 5) {
        gridYears.push(y)
      }

      gridYears.forEach(y => {
        const r = yearRadius(y)
        const isDecade = y % 10 === 0

        svg.append("path")
          .attr("d", d3.arc()
            .innerRadius(r)
            .outerRadius(r)
            .startAngle(-Math.PI / 2)
            .endAngle(Math.PI / 2))
          .attr("transform", `translate(${cx},${cy})`)
          .attr("fill", "none")
          .attr("stroke", "#ddd")
          .attr("stroke-width", 0.5)
          .attr("stroke-dasharray", "3,4")

        if (isDecade) {
          svg.append("text")
            .attr("x", cx - r)
            .attr("y", cy + 14)
            .attr("text-anchor", "middle")
            .attr("font-size", "11px")
            .attr("fill", "#666")
            .attr("font-family", "sans-serif")
            .text(y)

          svg.append("text")
            .attr("x", cx + r)
            .attr("y", cy + 14)
            .attr("text-anchor", "middle")
            .attr("font-size", "11px")
            .attr("fill", "#666")
            .attr("font-family", "sans-serif")
            .text(y)
        }
      })

      svg.append("path")
        .attr("d", d3.arc()
          .innerRadius(outerRadius * this.minInnerRadiusFactor)
          .outerRadius(outerRadius)
          .startAngle(-Math.PI / 2)
          .endAngle(Math.PI / 2))
        .attr("transform", `translate(${cx},${cy})`)
        .attr("fill", "none")
        .attr("stroke", "#aaa")
        .attr("stroke-width", 1.5)

      const nodes = this.buildNodes(
        data,
        d => {
          const hasPos = !this.isna(d.position)
          const angleDeg = hasPos ? d.position * 90 : 0
          const angle = angleDeg * Math.PI / 180
          const targetRadius = hasPos ? yearRadius(d.date) : outerRadius * 0.15

          return {
            x: cx + Math.sin(angle) * targetRadius,
            y: cy - Math.cos(angle) * targetRadius,
            hasPos
          }
        },
        scoreToR
      )

      const node = this.drawNodes(svg, nodes)

      this.simulateNodes(
        nodes,
        () => this.clampNodesToHemicycle(nodes, cx, cy, outerRadius)
      )

      node.attr("cx", d => d.x).attr("cy", d => d.y)
      this.drawCommonLegends(svg, width, scoreToR, "hemicycle")
    },

    //------------------------------------------------------------------
    // Draw
    //------------------------------------------------------------------
    draw(data) {
      const d3 = window.d3
      if (!d3) return

      const container = this.$refs.container
      container.innerHTML = ""

      const width = 900
      const height = 450

      const svg = d3
        .select(container)
        .append("svg")
        .attr("viewBox", `0 0 ${width} ${height}`)
        .attr("preserveAspectRatio", "xMidYMid meet")
        .style("width", "100%")
        .style("height", "100%")

      if (!data || data.length === 0) return

      this.drawSvgToggle(svg)

      const years = data.map(d => d.date).filter(v => !this.isna(v))
      const minYear = Math.min(...years)
      const maxYear = Math.max(...years)

      const scoreToR = d3
        .scaleSqrt()
        .domain(this.scaleDomain)
        .range(this.scaleRange)

      if (this.currentView === "hemicycle") {
        this.drawHemicycleView(svg, data, width, height, scoreToR, minYear, maxYear)
      } else {
        this.drawRectangularView(svg, data, width, height, scoreToR, minYear, maxYear)
      }
    },

    //------------------------------------------------------------------
    // Load D3
    //------------------------------------------------------------------
    loadD3(callback) {
      if (window.d3) return callback()

      if (document.getElementById("d3-loader")) {
        setTimeout(() => this.loadD3(callback), 50)
        return
      }

      const script = document.createElement("script")
      script.id = "d3-loader"
      script.src = "https://d3js.org/d3.v7.min.js"

      script.onload = () => {
        if (!window.d3 && typeof d3 !== "undefined") window.d3 = d3
        if (!window.d3) return console.error("D3 not available")
        callback()
      }

      document.head.appendChild(script)
    }
  }
}
</script>

<style scoped>
.hemicycle-wrapper {
  width: 100%;
}

.hemicycle-container {
  width: 100%;
  position: relative;
}

.tooltip {
  position: fixed;
  pointer-events: auto;
  background: white;
  border: 1px solid #ddd;
  padding: 8px 12px;
  font-size: 12px;
  font-family: sans-serif;
  border-radius: 6px;
  max-width: 180px;
  z-index: 10000;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);
}

.tooltip-link {
  color: inherit;
  text-decoration: none;
  cursor: pointer;
  display: block;
}

.tooltip-link:hover {
  text-decoration: underline;
}

.hidden {
  display: none;
}
</style>
