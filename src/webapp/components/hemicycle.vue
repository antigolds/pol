<template>
  <div>
    <div ref="container" class="hemicycle-container"></div>
    <div id="tooltip" class="tooltip hidden"></div>
  </div>
</template>

<script>
export default {
  name: 'Hemicycle',

  props: {
    data: { type: Array, required: true },
    scaleDomain: { type: Array, default: () => [0, 100] },
    scaleRange: { type: Array, default: () => [4, 16] },
    minInnerRadiusFactor: { type: Number, default: 0.3 },
    gap: { type: Number, default: 1 },
    colorInterpolation: { type: String, default: 'interpolateRdBu' },
    noPositionColor: { type: String, default: '#888' }
  },

  mounted() {
    this.loadD3(() => this.draw(this.data))
  },

  watch: {
    data(newData) {
      if (window.d3) this.draw(newData)
    }
  },

  methods: {
    isna(number) {
       return (number === null) || isNaN(number);
    },
    loadD3(callback) {
      if (window.d3) return callback()

      if (document.getElementById('d3-loader')) {
        setTimeout(() => this.loadD3(callback), 50)
        return
      }

      const script = document.createElement('script')
      script.id = 'd3-loader'
      script.src = 'https://d3js.org/d3.v7.min.js'

      script.onload = () => {
        if (!window.d3 && typeof d3 !== 'undefined') window.d3 = d3
        if (!window.d3) return console.error('❌ D3 not available')
        callback()
      }

      document.head.appendChild(script)
    },

    draw(data) {
      const d3 = window.d3
      if (!d3) return

      const container = this.$refs.container
      container.innerHTML = ''

      const width = 900
      const height = 500

      const svg = d3.select(container)
        .append("svg")
        .attr("width", width)
        .attr("height", height)

      const cx = width / 2
      const cy = height * 0.95
      const R = Math.min(width, height * 2) * 0.45

      // ==== Compute year scaling ====
      const years = data.map(d => d.date).filter(v => !this.isna(v))
      const minYear = Math.min(...years)
      const maxYear = Math.max(...years)

      const yearRadius = d3.scaleLinear()
        .domain([minYear, maxYear])
        .range([R * this.minInnerRadiusFactor, R])

      // ==== Size scale ====
      const scoreToR = d3.scaleSqrt()
        .domain(this.scaleDomain)
        .range(this.scaleRange)

      // ==== Hemicycle fill ====
      svg.append("path")
        .attr("d", d3.arc()
          .innerRadius(0)
          .outerRadius(R)
          .startAngle(-Math.PI/2)
          .endAngle(Math.PI/2))
        .attr("transform", `translate(${cx},${cy})`)
        .attr("fill", "#f4f7fb")

      // ==== Outline ====
      svg.append("path")
        .attr("d", d3.arc()
          .innerRadius(R * this.minInnerRadiusFactor)
          .outerRadius(R)
          .startAngle(-Math.PI/2)
          .endAngle(Math.PI/2))
        .attr("transform", `translate(${cx},${cy})`)
        .attr("fill", "none")
        .attr("stroke", "#333")
        .attr("stroke-width", 2)

        // ==== Year labels ====
        const midYear = Math.round((minYear + maxYear)/2)

        const labelData = [
          {year: minYear, r: R * this.minInnerRadiusFactor},
          {year: midYear, r: (R + R * this.minInnerRadiusFactor)/2},
          {year: maxYear, r: R}
        ]

        // labels à gauche (-90°) et droite (90°)
        labelData.forEach(d => {
          // gauche
          svg.append("text")
            .attr("x", cx - Math.sin(Math.PI/2) * d.r)
            .attr("y", cy + Math.cos(Math.PI/2) * d.r + 14) // 14px sous l'hémicycle
            .attr("text-anchor", "middle")
            .attr("font-size", "12px")
            .text(d.year)

          // droite
          svg.append("text")
            .attr("x", cx + Math.sin(Math.PI/2) * d.r)
            .attr("y", cy + Math.cos(Math.PI/2) * d.r + 14)
            .attr("text-anchor", "middle")
            .attr("font-size", "12px")
            .text(d.year)
        })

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

      const tooltip = d3.select("#tooltip")

      const interp = d3[this.colorInterpolation]

      const node = svg.selectAll("circle.node")
        .data(nodes)
        .enter()
        .append("circle")
        .attr("class", "node")
        .attr("r", d => d.r)
        .attr("fill", d =>
          d.hasPos
            ? interp((d.position + 1) / 2)
            : this.noPositionColor
        )
        .attr("stroke", "#333")
        .attr("opacity", 0.9)
        .on("mouseover", (event, d) => {
          tooltip
            .classed("hidden", false)
            .html(`
              <strong>${d.nom}</strong><br>
              Année : ${d.date}<br>
              Score : ${d.score}<br>
              Position : ${this.isna(d.position) ? "n/a" : d.position.toFixed(2)}
            `)
        })
        .on("mousemove", event => {
          tooltip
            .style("left", (event.pageX + 12) + "px")
            .style("top", (event.pageY - 20) + "px")
        })
        .on("mouseout", () => tooltip.classed("hidden", true))

      // ==== Physics ====
      const simulation = d3.forceSimulation(nodes)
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


      node
        .attr("cx", d => d.x)
        .attr("cy", d => d.y)
    }
  }
}
</script>

<style scoped>
.hemicycle-container {
  width: 100%;
  height: 500px;
  position: relative;
}

.tooltip {
  position: absolute;
  pointer-events: none;
  background: white;
  border: 1px solid #333;
  padding: 6px 10px;
  font-size: 12px;
  border-radius: 4px;
}

.hidden {
  display: none;
}
</style>
