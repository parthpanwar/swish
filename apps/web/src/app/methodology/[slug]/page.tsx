import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { CARDS, cardHtml } from "@/lib/methodology";

type Props = { params: Promise<{ slug: string }> };

export const dynamicParams = false; // only the listed cards exist

export function generateStaticParams() {
  return CARDS.map((c) => ({ slug: c.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  return { title: CARDS.find((c) => c.slug === slug)?.title ?? "Methodology" };
}

export default async function CardPage({ params }: Props) {
  const { slug } = await params;
  if (!CARDS.some((c) => c.slug === slug)) notFound();
  const html = await cardHtml(slug);
  if (!html) notFound();
  return (
    <div className="page-in space-y-6">
      <Link href="/methodology" className="inline-block font-mono text-xs font-semibold uppercase tracking-wide text-ink-soft hover:text-ink">
        ← Methodology
      </Link>
      {/* the model card, rendered from docs/models (project-authored Markdown) */}
      <article className="box box-shadow prose-card p-6" dangerouslySetInnerHTML={{ __html: html }} />
    </div>
  );
}
