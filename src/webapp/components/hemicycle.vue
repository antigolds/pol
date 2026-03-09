<template>
  <div>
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
      tooltipPinned: false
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

      // -------------------------------
      // coordonnées pointeur (mouse + touch)
      // -------------------------------
      const clientX =
        event.clientX ??
        event.touches?.[0]?.clientX ??
        event.changedTouches?.[0]?.clientX

      const clientY =
        event.clientY ??
        event.touches?.[0]?.clientY ??
        event.changedTouches?.[0]?.clientY

      if (clientX == null || clientY == null) return

      // -------------------------------
      // dimensions tooltip
      // -------------------------------
      const tooltipWidth = tooltipNode.offsetWidth || 120
      const screenWidth = window.innerWidth

      // -------------------------------
      // flip gauche / droite
      // -------------------------------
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
      if (tooltip.contains(event.target)) return // clic dans tooltip => pas fermer

      this.tooltipPinned = false
      this.hideTooltip()
    },

    //------------------------------------------------------------------
    // Utils
    //------------------------------------------------------------------
    isna(number) {
      return number === null || isNaN(number)
    },

    /** Luminance perçue (0–1) pour décider texte clair ou foncé sur fond coloré */
    hexToLuminance(hex) {
      if (!hex || typeof hex !== 'string') return 0.5
      let r, g, b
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
        if (!window.d3) return console.error("❌ D3 not available")
        callback()
      }

      document.head.appendChild(script)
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

      const cx = width / 2
      const cy = height * 0.95
      const R = Math.min(width, height * 2) * 0.45

      //-------------------------
      // Compute years
      //-------------------------
      const years = data.map(d => d.date).filter(v => !this.isna(v))
      const minYear = Math.min(...years)
      const maxYear = Math.max(...years)

      const yearRadius = d3
        .scaleLinear()
        .domain([minYear, maxYear])
        .range([R * this.minInnerRadiusFactor, R])

      //-------------------------
      // scoring scale
      //-------------------------
      const scoreToR = d3
        .scaleSqrt()
        .domain(this.scaleDomain)
        .range(this.scaleRange)

      //-------------------------
      // hemicycle background
      //-------------------------
      svg
        .append("path")
        .attr(
          "d",
          d3
            .arc()
            .innerRadius(R * this.minInnerRadiusFactor)
            .outerRadius(R)
            .startAngle(-Math.PI / 2)
            .endAngle(Math.PI / 2)
        )
        .attr("transform", `translate(${cx},${cy})`)
        .attr("fill", "#f4f7fb")

      // year gridlines (every 5 years, labels every 10)
      const gridYears = []
      for (let y = minYear - (minYear % 5) + 5; y <= maxYear; y += 5)
        gridYears.push(y)

      gridYears.forEach(y => {
        const r = yearRadius(y)
        const isDecade = y % 10 === 0

        svg.append("path")
          .attr("d", d3.arc()
            .innerRadius(r)
            .outerRadius(r)
            .startAngle(-Math.PI/2)
            .endAngle(Math.PI/2))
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

      // ==== Outline ====
      svg.append("path")
        .attr("d", d3.arc()
          .innerRadius(R * this.minInnerRadiusFactor)
          .outerRadius(R)
          .startAngle(-Math.PI/2)
          .endAngle(Math.PI/2))
        .attr("transform", `translate(${cx},${cy})`)
        .attr("fill", "none")
        .attr("stroke", "#aaa")
        .attr("stroke-width", 1.5)


      // ==== Prepare nodes ====
      const nodes = data.map((d, i) => {
        const hasPos = !this.isna(d.position)
        const angleDeg = hasPos ? d.position * 90 : 0
        const angle = angleDeg * Math.PI / 180

        const targetRadius = hasPos
          ? yearRadius(d.date)
          : R * 0.15

        return {
          id: i,
          ...d,
          hasPos,
          angle,
          r: scoreToR(d.score),
          x: cx + Math.sin(angle) * targetRadius,
          y: cy - Math.cos(angle) * targetRadius,
          tx: cx + Math.sin(angle) * targetRadius,
          ty: cy - Math.cos(angle) * targetRadius
        }
      })

      //-------------------------
      // draw nodes
      //-------------------------
      const node = svg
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

        // hover (desktop)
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
        .on("mouseout", (event) => {
          d3.select(event.currentTarget)
            .attr("opacity", 0.85)
            .attr("stroke-width", 0.5)
          if (!this.tooltipPinned) this.hideTooltip()
        })

        // click → desktop open, mobile pin
        .on("click", (event, d) => {
          event.stopPropagation()
          const isDesktop = window.matchMedia("(pointer: fine)").matches

          if (isDesktop) {
            if (d.url) window.open(d.url, "_blank")
            return
          }

          // mobile behavior
          this.tooltipPinned = true
          this.showTooltip(event, d)
        })

      //-------------------------
      // physics / positioning
      //-------------------------
      const simulation = d3
        .forceSimulation(nodes)
        .stop()
        .force("collide", d3.forceCollide().radius(d => d.r + this.gap))
        .force("x", d3.forceX(d => d.tx).strength(0.2))
        .force("y", d3.forceY(d => d.ty).strength(0.2))

      for (let i = 0; i < 300; i++) {
          simulation.tick()

          nodes.forEach(d => {
            const dx = d.x - cx
            const dy = cy - d.y
            let r = Math.sqrt(dx*dx + dy*dy)
            let theta = Math.atan2(dx, dy)

            // ---- max radius tenant compte du rayon du node et du gap
            const maxR = (d.hasPos ? R : R * this.minInnerRadiusFactor) - d.r - this.gap
            r = Math.min(r, maxR)

            // ---- clamp angle [-pi/2, pi/2]
            theta = Math.max(-Math.PI/2, Math.min(Math.PI/2, theta))

            // ---- convert back to cartesian
            d.x = cx + Math.sin(theta) * r
            d.y = cy - Math.cos(theta) * r

            // ---- clamp under horizontal line (y <= cy - r)
            if (d.y > cy - d.r) d.y = cy - d.r
          })
        }

      node.attr("cx", d => d.x).attr("cy", d => d.y)

      //-------------------------
      // Légende des tailles (haut droite) — cercles sans chevauchement, labels à droite des cercles
      //-------------------------
      if (this.sizeLegend && this.sizeLegend.length > 0) {
        const sorted = [...this.sizeLegend].sort((a, b) => (a.score || 0) - (b.score || 0))
        const gap = 6
        const radii = sorted.map(item => scoreToR(Number(item.score)))
        const maxR = Math.max(...radii)
        const legendRight = 130
        const circleCx = legendRight - maxR - 2
        const legendSize = svg.append("g").attr("class", "legend-size").attr("transform", `translate(${width - legendRight - 10}, 24)`)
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
      }

      //-------------------------
      // Légende des couleurs / partis (haut gauche) — inline, taille au texte, retour à la ligne tous les 5 badges
      //-------------------------
      if (this.colorLegend && this.colorLegend.length > 0) {
        const badgesPerRow = 5
        const badgeHeight = 20
        const badgePaddingH = 6
        const badgeGap = 4
        const fontSize = 11
        const charWidthEstimate = 6.2
        const legendColor = svg.append("g").attr("class", "legend-color").attr("transform", "translate(20, 24)")
        let x = 0
        let y = 0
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
        })
      }
    }
  }
}
</script>

<style scoped>
.hemicycle-container {
  width: 100%;
  position: relative;
  margin-top: 4rem;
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
