(() => {
  const endpoint = __CV_LIVE_ENDPOINT__;
  const fields = {
    name: "cvName", headline: "cvHeadline", location: "cvLocation",
    phone: "cvPhone", email: "cvEmail", summary: "cvSummary", interests: "cvInterests",
  };
  const timeline = {
    Experience: "Kinh nghiệm làm việc", Project: "Dự án kỹ thuật", Education: "Học vấn",
  };
  const responsiveGrid = "grid grid-cols-1 sm:grid-cols-12 gap-2 sm:gap-0";
  const skillsGrid = "grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-3.5 text-[11px] uppercase tracking-wider font-medium text-[#2B2B2B]";

  function node(tag, classes, text) {
    const element = document.createElement(tag);
    if (classes) element.className = classes;
    if (text) element.textContent = text;
    return element;
  }

  function link(href, classes, label) {
    let url;
    try {
      url = new URL(href);
    } catch {
      return null;
    }
    if (url.protocol !== "https:" || url.username || url.password) return null;
    const anchor = node("a", classes, label);
    anchor.href = url.href;
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
    return anchor;
  }

  function personalItem([title, subtitle, , , metric]) {
    const item = node("div");
    const anchor = link(metric,
      "inline-flex items-center gap-1 text-neutral-200 hover:text-white underline decoration-white/35 underline-offset-2 transition-colors font-mono text-[11.5px]",
      subtitle);
    if (anchor) anchor.append(node("span", "no-print text-[10px] opacity-75", "↗"));
    item.append(node("p", "font-semibold text-white", title), anchor || node("p", "text-neutral-300", subtitle));
    return item;
  }

  function progress(value, fallback, track, fill) {
    const bar = node("div", "h-1.5 w-full " + track);
    const level = node("div", "h-full " + fill);
    const number = value ? Number(value.replace(/%$/, "")) : NaN;
    level.style.width = (Number.isFinite(number) ? Math.min(100, Math.max(0, number)) : fallback) + "%";
    bar.append(level);
    return bar;
  }

  function languageItem([title, subtitle, , role]) {
    const item = node("div");
    const label = node("div", "flex justify-between mb-1");
    label.append(node("span", "", title));
    if (subtitle) label.append(node("span", "text-neutral-400", subtitle));
    item.append(label, progress(role, 0, "bg-white/20", "bg-white"));
    return item;
  }

  function achievementItem([title, subtitle]) {
    const item = node("p");
    item.append(node("strong", "font-semibold text-white", title + ":"), " " + subtitle);
    return item;
  }

  function timelineItem([title, subtitle, period, role, metric, label, description], isEducation) {
    const item = node("div", responsiveGrid);
    const meta = node("div", "sm:col-span-4 pr-4");
    const titleClasses = "text-[12px] font-bold uppercase text-[#2B2B2B]";
    const titleLink = !isEducation && link(metric, titleClasses + " underline", title);
    meta.append(titleLink || node("p", titleClasses, title),
      node("p", "text-[11.5px] text-neutral-500", subtitle),
      node("p", "text-[11px] text-neutral-500 mt-0.5", period));
    const detail = node("div", "sm:col-span-8 relative sm:pl-6 sm:border-l border-neutral-400");
    detail.append(node("span", "hidden sm:block absolute -left-[5px] top-1.5 w-2.5 h-2.5 rounded-full bg-[#3B3B3B]"));
    if (role) detail.append(node("p", "text-[12px] font-semibold", role));
    const badge = isEducation
      ? metric && node("span", "text-[11.5px] font-bold", metric)
      : link(metric, "no-print underline", label || "Liên kết ↗");
    if (badge) {
      const badges = node("div", "flex items-center justify-end gap-2");
      badges.append(badge);
      detail.append(badges);
    }
    detail.append(node("p", "text-[12px] text-neutral-600 mt-1 leading-relaxed", description));
    item.append(meta, detail);
    return item;
  }

  function skillItem([title, , , role]) {
    const item = node("div");
    item.append(node("p", "mb-1", title), progress(role, 75, "bg-neutral-200", "bg-[#3B3B3B]"));
    return item;
  }

  function section(title, headingClasses, contentClasses, entries) {
    const wrapper = node("section");
    const content = node("div", contentClasses);
    content.append(...entries);
    wrapper.append(node("h2", headingClasses, title), content);
    return wrapper;
  }

  function slot(name) {
    const comments = document.createTreeWalker(document.getElementById("cvSheet"), NodeFilter.SHOW_COMMENT);
    let first;
    while (comments.nextNode()) {
      const marker = comments.currentNode;
      if (marker.data.trim() === "cv:" + name) first = marker;
      if (first && marker.data.trim() === "/cv:" + name && marker.parentNode === first.parentNode) {
        const range = document.createRange();
        range.setStartAfter(first);
        range.setEndBefore(marker);
        return range;
      }
    }
    throw new Error("Missing CV section");
  }

  function update({ profile, sections }) {
    const keys = ["PersonalInfo", "Language", "Achievement", ...Object.keys(timeline), "Skill"];
    if (!profile || !sections || !keys.every(key => Array.isArray(sections[key]) &&
      sections[key].every(row => Array.isArray(row) && row.length === 7 && row.every(value => typeof value === "string")))) {
      throw new Error("Invalid CV response");
    }

    const heading = "font-display text-base font-semibold uppercase tracking-wider text-[#2B2B2B] pb-1.5 border-b border-neutral-400";
    const content = Object.entries(timeline).filter(([key]) => sections[key].length).map(([key, title]) =>
      section(title, heading, "mt-3.5 space-y-4", sections[key].map(row => timelineItem(row, key === "Education"))));
    if (sections.Skill.length) {
      content.push(section("Kỹ năng", heading, "mt-3.5 " + skillsGrid, sections.Skill.map(skillItem)));
    }
    const achievements = sections.Achievement.length ? [
      node("div", "border-t border-white/20"),
      section("Thành tích", "font-display text-sm tracking-widest uppercase font-semibold text-white mb-2",
        "space-y-2 text-[11.5px] text-neutral-300", sections.Achievement.map(achievementItem)),
    ] : [];
    const groups = [
      [slot("personal"), sections.PersonalInfo.map(personalItem)],
      [slot("languages"), sections.Language.map(languageItem)],
      [slot("achievements"), achievements],
      [slot("sections"), content],
    ];

    for (const [key, id] of Object.entries(fields)) {
      if (typeof profile[key] === "string" && (key !== "name" || profile[key].trim())) {
        document.getElementById(id).textContent = profile[key];
      }
    }
    const name = document.getElementById("cvName").textContent.trim();
    document.title = "CV — " + name;
    const initials = document.querySelector("#avatarBox > span");
    if (initials && name) {
      const words = name.split(/\s+/);
      initials.textContent = (words.length > 1 ? words[0][0] + words.at(-1)[0] : name.slice(0, 2)).toUpperCase();
    }
    for (const [range, entries] of groups) {
      const fragment = document.createDocumentFragment();
      fragment.append(...entries);
      range.deleteContents();
      range.insertNode(fragment);
    }
    requestAnimationFrame(applyAutoFit);
  }

  async function refresh() {
    try {
      const response = await fetch(endpoint, {
        cache: "no-store", credentials: "omit", signal: AbortSignal.timeout(8000),
      });
      if (!response.ok) throw new Error("CV request failed");
      update(await response.json());
    } catch {
      showToast("Chưa thể tải CV mới. Đang hiển thị bản đã xuất bản.");
    }
  }

  refresh();
})();
